"""Tool-calling agent for the Intelligent Hotel Assistant.

Architecture (honest):
  Agent = LLM backend + tool registry + ReAct loop.
  The LLM NEVER invents hotel facts: every fact comes from a tool call
  over our own dataset (1,483 hotels, ABSA scores, RAG index).

Backends:
  - OllamaBackend : real local LLM (Llama-3.1 via Ollama) with tool calling.
  - RuleBasedBackend: deterministic fallback orchestrator for offline use /
    evaluation when no LLM is available. Clearly labeled, not an LLM.

Tools:
  - search_hotels     : semantic RAG search over hotel documents
  - recommend_hotels  : ranked recommendations (city/budget/rating/aspect)
  - get_hotel_aspects : ABSA aspect sentiment scores for one hotel
  - get_hotel_details : full record for one hotel
"""
import json
import re
from pathlib import Path

from .rag import RetrievalUnavailable


def _load_system_prompt():
    """Load the versioned system prompt from prompts/ollama_system.md.

    Falls back to the inline copy below if the file is not present
    (e.g. a deployment that does not ship prompts/). The fallback
    text must stay identical to prompts/ollama_system.md.
    """
    path = Path(__file__).resolve().parents[2] / 'prompts' \
        / 'ollama_system.md'
    try:
        text = path.read_text(encoding='utf-8')
        # Strip the header comment (everything up to the --- line).
        if '\n---\n' in text:
            text = text.split('\n---\n', 1)[1]
        return text.strip()
    except OSError:
        return _OLLAMA_SYSTEM_FALLBACK


_OLLAMA_SYSTEM_FALLBACK = """You are a hotel assistant. You have tools: {tools}.
Think step by step. Call tools with JSON like:
{"tool": "recommend_hotels", "args": {"city": "Lahore", "max_price": 30000}}
After tool results, answer the user in English only, citing hotel names and
real numbers from the tool results only. Never invent hotels or prices.
Never answer in Urdu, Hindi, Roman Urdu, or any other language — English
only. Always write prices in PKR, like "PKR 5,414" — never use the rupee symbol."""

OLLAMA_SYSTEM = _load_system_prompt()


class BackendUnavailable(RuntimeError):
    """The chosen LLM backend (e.g. Ollama) could not be reached/used."""


# ---------------------------------------------------------------- tools ----
TOOLS = {
    'search_hotels': {
        'description': ('Semantic search over hotel descriptions using the '
                        'ChromaDB RAG index. Use for vague/meaning queries '
                        'like "a peaceful place".'),
        'parameters': {'query': 'search text', 'k': 'top-k (default 5)'},
    },
    'recommend_hotels': {
        'description': ('Ranked hotel recommendations with filters. Use when '
                        'the user gives city, budget, rating or hotel type.'),
        'parameters': {'city': 'city name', 'max_price': 'PKR number',
                       'min_rating': 'min rating',
                       'max_rating': 'rating strictly below this',
                       'aspect_focus': 'food/cleanliness/staff/location/'
                                       'room/value',
                       'top_n': 'how many'},
    },
    'get_hotel_aspects': {
        'description': ('ABSA aspect sentiment scores (0-100) for one hotel: '
                        'food, cleanliness, staff, location, room, value. '
                        'Use to check "negative reviews" or aspect quality.'),
        'parameters': {'hotel_id': 'hotel id like LHR-001'},
    },
    'get_hotel_details': {
        'description': 'Full record (address, price, rating, amenities).',
        'parameters': {'hotel_id': 'hotel id'},
    },
}


class AgentContext:
    def __init__(self, hotels, aspect_blend, reviews=None,
                 chroma_collection=None):
        self.hotels = hotels
        self.aspects = aspect_blend
        self.reviews = reviews
        self.collection = chroma_collection


def _to_num(v, cast=float, default=None):
    """LLMs often send numbers as strings ("30000", "30,000"); coerce."""
    if v is None or v == '':
        return default
    try:
        return cast(str(v).replace(',', '')) if isinstance(v, str) \
            else cast(v)
    except (TypeError, ValueError):
        return default


def _closed_hotel_ids(hotels):
    """hotel_ids never shown: permanently closed or duplicate rows."""
    if 'verification_status' not in hotels.columns:
        return set()
    m = hotels['verification_status'].fillna('').str.contains(
        'permanently_closed|duplicate_of', case=False, na=False)
    return set(hotels.loc[m, 'hotel_id'])


def execute_tool(name, args, ctx):
    """Run one tool against OUR data. Returns JSON-serializable result."""
    args = args if isinstance(args, dict) else {}
    if name == 'search_hotels':
        from . import rag
        try:
            res = rag.retrieve(str(args.get('query', '')),
                               k=_to_num(args.get('k'), int, 5),
                               collection=ctx.collection)
        except RetrievalUnavailable as e:
            print(f'search_hotels: semantic unavailable, keyword '
                  f'fallback ({e})')
            # Semantic search cannot load on this host (e.g. Vercel
            # read-only HOME blocked the ONNX model cache): fall back
            # to keyword search so chat still answers, never a 503.
            res = rag.keyword_retrieve(str(args.get('query', '')),
                                       ctx.hotels,
                                       k=_to_num(args.get('k'), int, 5))
        closed = _closed_hotel_ids(ctx.hotels)
        out = []
        for r in res:
            if r['hotel_id'] in closed:
                continue  # never surface permanently closed hotels
            row = ctx.hotels[ctx.hotels['hotel_id'] == r['hotel_id']]
            if not row.empty:
                out.append({'hotel_id': r['hotel_id'],
                            'hotel_name': row.iloc[0]['hotel_name'],
                            'city': row.iloc[0]['city'],
                            'distance': round(r['distance'], 4)})
        return out
    if name == 'recommend_hotels':
        from . import recommender
        out = recommender.recommend(
            ctx.hotels, ctx.aspects,
            city=args.get('city') or None,
            max_price=_to_num(args.get('max_price')),
            min_price=_to_num(args.get('min_price')),
            min_rating=_to_num(args.get('min_rating')),
            max_rating=_to_num(args.get('max_rating')),
            prefer_tier=_to_num(args.get('prefer_tier'), int),
            aspect_focus=args.get('aspect_focus') or None,
            top_n=max(1, _to_num(args.get('top_n'), int, 5)),
            amenities=args.get('amenities') or None)
        if out.empty:  # no match: recommender returns the unfiltered schema
            return []
        cols = ['hotel_id', 'hotel_name', 'city', 'price_pkr',
                'overall_rating', 'score', 'why']
        return out[cols].astype(object).fillna('').to_dict('records')
    if name == 'get_hotel_aspects':
        from . import data_loader
        if 'hotel_id' not in args:
            return {'error': 'missing argument: hotel_id'}
        prof = data_loader.hotel_aspect_profile(str(args['hotel_id']),
                                                ctx.aspects)
        return prof
    if name == 'get_hotel_details':
        if 'hotel_id' not in args:
            return {'error': 'missing argument: hotel_id'}
        row = ctx.hotels[ctx.hotels['hotel_id'] == str(args['hotel_id'])]
        if row.empty:
            return {'error': 'not found'}
        d = row.iloc[0].fillna('').to_dict()
        return {k: d.get(k, '') for k in
                ('hotel_id', 'hotel_name', 'city', 'hotel_type',
                 'full_address', 'overall_rating', 'price_pkr_snapshot',
                 'price_tier')}
    return {'error': f'unknown tool {name}'}


# ------------------------------------------------- rule-based backend ----
# Whole words only: a bare "bad" used to match inside "Islamabad" and
# "Faisalabad", wrongly switching on the negative-review filter.
NEG_WORDS = re.compile(
    r'\b(?:negative|bad|bura|badtameez|ganda|gandi|kharab|na hon|nah hon|'
    r'na ho)\b', re.I)
ASPECT_WORDS = {'khana': 'food', 'food': 'food',
                'staff': 'staff', 'amla': 'staff',
                'safai': 'cleanliness', 'clean': 'cleanliness',
                'kamra': 'room', 'room': 'room',
                'location': 'location', 'jagah': 'location',
                'price': 'value', 'sasta': 'value', 'cheap': 'value'}


class RuleBasedBackend:
    """Deterministic orchestrator (NOT an LLM). Plans tool calls from the
    parsed query, executes them, filters, and writes the answer. Used when
    no LLM is available; the tool trace is real."""

    name = 'rule-based (deterministic fallback, not an LLM)'

    def run(self, user_message, ctx):
        from . import query_parser
        p = query_parser.parse(user_message or '')
        trace = []

        def call(name, args):
            trace.append({'tool': name, 'args': args})
            res = execute_tool(name, args, ctx)
            trace[-1]['result_count'] = (len(res) if isinstance(res, list)
                                         else 1)
            return res

        # Step 1: candidates (semantic if vague, recommender if filters)
        vague = not (p['city'] or p['max_price'] or p['min_rating']
                     or p.get('max_rating') is not None
                     or p['amenities'])
        if vague:
            cands = call('search_hotels',
                         {'query': user_message, 'k': 10})
            ids = [c['hotel_id'] for c in cands]
        else:
            recs = call('recommend_hotels',
                        {'city': p['city'], 'max_price': p['max_price'],
                         'min_price': p.get('min_price'),
                         'min_rating': p['min_rating'],
                         'max_rating': p.get('max_rating'),
                         'prefer_tier': p.get('prefer_tier'),
                         'aspect_focus': p.get('aspect_focus'),
                         'top_n': 10,
                         'amenities': p['amenities']})
            ids = [r['hotel_id'] for r in recs]

        # Step 1b: sentiment filter needs hotels WITH aspect data —
        # seed them into the pool (city-filtered if city known)
        # A max-rating request ("bad rating hotels") explicitly wants
        # low-rated hotels; the no-negative-reviews filter must not
        # override it and seed high-rated aspect hotels into the pool.
        wants_clean = bool(NEG_WORDS.search(user_message or '')) \
            and p.get('max_rating') is None
        if wants_clean and ctx.aspects is not None:
            have_asp = list(ctx.aspects['hotel_id'].unique())
            if p['city']:
                city_ids = set(ctx.hotels[
                    ctx.hotels['city'].str.lower() == p['city'].lower()
                ]['hotel_id'])
                have_asp = [h for h in have_asp if h in city_ids]
            ids = have_asp + [h for h in ids if h not in have_asp]

        # Step 1c: NEVER recommend permanently closed or duplicate hotels
        # (Grand Regency closed; Marriot Hotel + Best Western FSD-012 dups)
        if 'verification_status' in ctx.hotels.columns:
            closed = set(ctx.hotels[ctx.hotels['verification_status']
                                    .fillna('').str.contains(
                                        'permanently_closed|duplicate_of',
                                        case=False,
                                        na=False)]['hotel_id'])
            ids = [h for h in ids if h not in closed]

        # Step 2: sentiment filter if user rejects negativity
        # HONEST: only hotels WITH aspect data can be checked; others are
        # marked unchecked (never silently passed).
        # hotel_aspect_profile -> {aspect: mean_score}; label via _lbl().
        from .data_loader import hotel_aspect_profile, _lbl
        aspects_of, checked_ids, unchecked_ids = {}, [], []
        if wants_clean and ids:
            for hid in ids[:15]:
                prof = call('get_hotel_aspects', {'hotel_id': hid})
                if prof:
                    aspects_of[hid] = prof
                    checked_ids.append(hid)
                else:
                    unchecked_ids.append(hid)
            ids = [hid for hid in checked_ids
                   if all(_lbl(s) != 'Negative'
                          for s in aspects_of[hid].values())]
            det = [call('get_hotel_details', {'hotel_id': h}) for h in ids[:5]]
        else:
            det = [call('get_hotel_details', {'hotel_id': h})
                   for h in ids[:5]]

        # Step 3: answer
        lines = []
        for d in det:
            if d.get('error'):
                continue
            price = d.get('price_pkr_snapshot', '')
            price_s = f"PKR {int(float(price)):,}" if price not in ('', None) \
                else 'price unknown'
            asp = aspects_of.get(d['hotel_id'], {})
            asp_s = ''
            if asp:
                best = sorted(asp.items(), key=lambda kv: kv[1],
                              reverse=True)[:2]
                asp_s = ' | ' + ', '.join(f"{a} {s:.0f}/100"
                                          for a, s in best)
            rating = d.get('overall_rating', '')
            rating_s = (f" — rating {float(rating):.1f}/5"
                        if rating not in ('', None) else '')
            lines.append(f"- {d['hotel_name']} ({d['city']}) — {price_s}"
                         f"{rating_s}{asp_s}")
        filt_note = (' (hotels with negative reviews were removed)'
                     if wants_clean else '')
        unchecked_note = (f"\n{len(unchecked_ids)} hotels had no review "
                          f"data — they could not be checked."
                          if wants_clean and unchecked_ids else '')
        answer = (f"Found {len(lines)} hotels in {len(trace)} tool "
                  f"calls{filt_note}:\n" + "\n".join(lines) + unchecked_note
                  if lines else
                  "No hotel found — try relaxing the filters.")
        # Gap 10: evidence - the exact dataset hotels this answer is
        # grounded in, so the UI can cite them (no invented sources).
        evidence = [{'hotel_id': d['hotel_id'],
                     'hotel_name': d.get('hotel_name', ''),
                     'city': d.get('city', '')}
                    for d in det if not d.get('error')]
        return {'answer': answer, 'trace': trace,
                'backend': self.name, 'evidence': evidence}


def _evidence_of(res):
    """Gap 10: turn a tool result into UI-citable evidence entries -
    the dataset hotels an answer is grounded in (id, name, city, and
    the retrieval distance when the result came from RAG search)."""
    if not isinstance(res, list):
        return []
    out = []
    for r in res:
        if isinstance(r, dict) and r.get('hotel_id'):
            e = {'hotel_id': r['hotel_id'],
                 'hotel_name': r.get('hotel_name', ''),
                 'city': r.get('city', '')}
            if 'distance' in r:
                e['distance'] = r['distance']
            out.append(e)
    return out


# ------------------------------------------------------ ollama backend ----
# Non-English scripts the small local models sometimes slip into when
# answering (Devanagari = Hindi, Arabic block = Urdu script), plus a
# Roman-Urdu word check. The guard below keeps all of them out of the
# user's answer: answers are English only.
_NON_ENGLISH_SCRIPT_RE = re.compile(r'[ऀ-ॿ؀-ۿ]')
_ROMAN_URDU_WORDS = {
    'hai', 'hain', 'ka', 'ki', 'ke', 'mein', 'wala', 'wale', 'wali',
    'chahiye', 'bohat', 'acha', 'raha', 'rahi', 'gaya', 'gayi', 'nahi',
    'bhi', 'aur', 'se', 'par', 'ye', 'wo', 'kar', 'ho', 'tha', 'thi',
    'aap', 'tum', 'mera', 'meri', 'is', 'us', 'inka', 'unka', 'kis',
    'kya', 'kyun', 'kahan', 'kab', 'sath', 'liye', 'bina', 'baad',
    'pehle', 'agar', 'toh', 'batao', 'karo', 'milega', 'milenge',
}


def _looks_non_english(text):
    """True if the text slipped out of English: a non-English script, or
    several Roman-Urdu function words (they do not occur in normal
    English prose; hotel names alone never reach the threshold)."""
    if _NON_ENGLISH_SCRIPT_RE.search(text):
        return True
    words = re.findall(r"[a-z']+", text.lower())
    hits = sum(1 for w in words if w in _ROMAN_URDU_WORDS)
    return hits >= 3

# OLLAMA_SYSTEM is loaded from prompts/ollama_system.md at import time
# (see _load_system_prompt above); the inline fallback lives in
# _OLLAMA_SYSTEM_FALLBACK and must match that file.


class OllamaBackend:
    """Real local LLM tool calling via Ollama (needs `ollama serve` +
    a pulled model, e.g. `ollama pull llama3.1`)."""

    name = 'ollama/llama3.1 (local LLM)'

    # 127.0.0.1, not 'localhost': on Windows 'localhost' can resolve to IPv6
    # (::1) while Ollama listens on IPv4 (same issue the README notes).
    def __init__(self, model='llama3.1',
                 base_url='http://127.0.0.1:11434'):
        self.model = model
        self.base_url = base_url
        # Label must name the model actually in use (was hardcoded to
        # llama3.1 even when another model was passed — found in the
        # 2026-11-08 live test, which ran qwen2.5-1.5b).
        self.name = f'ollama/{model} (local LLM)'

    def _chat(self, messages):
        import urllib.error
        import urllib.request
        req = urllib.request.Request(
            self.base_url + '/api/chat',
            data=json.dumps({'model': self.model, 'messages': messages,
                             'stream': False}).encode(),
            headers={'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read())['message']['content']
        except urllib.error.HTTPError as e:
            detail = e.read().decode('utf-8', 'ignore')[:200]
            raise BackendUnavailable(
                f"Ollama returned HTTP {e.code} for model '{self.model}' "
                f"(is it pulled? `ollama pull {self.model}`): {detail}") from e
        except (urllib.error.URLError, TimeoutError, ConnectionError,
                OSError) as e:
            raise BackendUnavailable(
                f'Cannot reach Ollama at {self.base_url} — start it with '
                f'`ollama serve` ({e})') from e
        except (KeyError, ValueError) as e:
            raise BackendUnavailable(
                f'Unexpected response from Ollama: {e}') from e

    @staticmethod
    def _extract_tool_call(text):
        """Find the first JSON object containing a "tool" key.

        Handles NESTED braces (the documented format has an "args" object
        inside the call) — the old regex `[^{}]*` could never match it.
        """
        dec = json.JSONDecoder()
        for m in re.finditer(r'\{', text):
            try:
                obj, _ = dec.raw_decode(text[m.start():])
            except ValueError:
                continue
            if isinstance(obj, dict) and isinstance(obj.get('tool'), str):
                return obj
        return None

    @staticmethod
    def _format_results(res):
        """Deterministic English answer built ONLY from a tool result
        (used when the model's own wording has to be discarded)."""
        if not isinstance(res, list) or not res:
            return None
        lines = []
        for r in res[:5]:
            if not isinstance(r, dict) or not r.get('hotel_name'):
                continue
            parts = [f"- {r['hotel_name']} ({r.get('city', '')})"]
            try:
                if r.get('price_pkr') not in ('', None):
                    parts.append(f"PKR {int(float(r['price_pkr'])):,}")
            except (TypeError, ValueError):
                pass
            if r.get('overall_rating') not in ('', None):
                parts.append(f"rating {r['overall_rating']}")
            try:
                if r.get('score') not in ('', None):
                    parts.append(f"score {float(r['score']):.3f}")
            except (TypeError, ValueError):
                pass
            lines.append(' — '.join(parts))
        if not lines:
            return None
        return ('Here are the top results from the dataset:\n' +
                '\n'.join(lines))

    @classmethod
    def _clean_answer(cls, reply, last_res=None):
        """Enforce English-only answers. Prices in our data are PKR
        (never the rupee symbol). If the small model slips into Urdu,
        Hindi, Roman Urdu, or any non-English wording, its text is NOT
        shown: the answer is rebuilt from the tool result instead, so
        what the user sees is always clean English with real data."""
        if not isinstance(reply, str):
            return reply
        cleaned = reply.replace('₹', 'PKR ')
        if _looks_non_english(cleaned):
            fallback = cls._format_results(last_res)
            if fallback:
                return fallback
            cleaned = _NON_ENGLISH_SCRIPT_RE.sub('', cleaned)
        return cleaned

    def run(self, user_message, ctx, max_steps=5):
        tools_desc = json.dumps(
            {k: v['description'] for k, v in TOOLS.items()},
            ensure_ascii=False)
        messages = [
            {'role': 'system',
             # .replace, not .format: the prompt contains a literal JSON
            # example with braces, so .format would treat them as fields.
            'content': OLLAMA_SYSTEM.replace('{tools}', tools_desc)},
            {'role': 'user', 'content': user_message},
        ]
        trace = []
        last_res = None
        for _ in range(max_steps):
            reply = self._chat(messages)
            call = self._extract_tool_call(reply)
            if not call:
                return {'answer': self._clean_answer(reply, last_res),
                        'trace': trace, 'backend': self.name,
                        'evidence': _evidence_of(last_res)}
            args = call.get('args', {})
            try:
                res = execute_tool(call['tool'], args, ctx)
            except RetrievalUnavailable as e:
                # search_hotels already falls back to keyword search;
                # anything still raising here is reported to the LLM
                # as a tool error, not surfaced to the user as a 503.
                res = {'error': f'retrieval unavailable: {e}'}
            except Exception as e:  # tell the LLM, don't crash the request
                res = {'error': f'{type(e).__name__}: {e}'}
            last_res = res
            trace.append({'tool': call['tool'],
                          'args': args if isinstance(args, dict) else {},
                          'result_count': len(res)
                          if isinstance(res, list) else 1})
            messages.append({'role': 'assistant', 'content': reply})
            messages.append({'role': 'user',
                             'content': 'Tool result:\n' +
                             json.dumps(res, ensure_ascii=False)[:4000] +
                             '\nNow answer the user in English only, '
                             'using only these results.'})
        return {'answer': 'Tool limit reached.', 'trace': trace,
                'backend': self.name, 'evidence': _evidence_of(last_res)}


# ------------------------------------------------------------- entry ----
def chat(user_message, ctx, backend='rule'):
    """Run the agent. backend='rule' (offline) or an OllamaBackend()."""
    b = backend if not isinstance(backend, str) else RuleBasedBackend()
    out = b.run(user_message, ctx)
    out['tools_available'] = list(TOOLS)
    return out
