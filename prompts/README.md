# Prompt templates — Intelligent Hotel Assistant

Version-controlled prompts for the tool-calling agent. Every template
is a plain file so a change is reviewable in git. The rule-based
fallback backend does NOT use these — it is deterministic code, not
an LLM, and must never be presented as one.

## Files

| file | used when |
|---|---|
| `ollama_system.md` | every LLM turn — the system prompt (loaded by `agent.py`) |
| `preference_extraction.md` | before any tool call — parse the message into filters |
| `tool_selection.md` | ReAct step — pick the one next tool |
| `recommendation.md` | after `recommend_hotels` returns |
| `budget_search.md` | the main constraint is a budget |
| `comparison.md` | user asks to compare 2–3 hotels |
| `rag_qa.md` | factual question answered from RAG evidence |
| `explanation.md` | "why this hotel?" — per-factor breakdown |
| `missing_info.md` | city or budget is missing, ask for one thing |
| `follow_up.md` | after an answer — offer the next step |

## Nine Elements mapping

Each template is checked against the nine prompt elements
(role, task, context, constraints, examples, output format,
tone, tools/data, verification). "—" means the element lives in
the system prompt instead of the template.

| template | role | task | context | constraints | examples | output format | tone | tools/data | verification |
|---|---|---|---|---|---|---|---|---|---|
| ollama_system | assistant | tool calling | — | English only, PKR, never invent | tool-call JSON | JSON then answer | plain English | tool registry | cite tool results only |
| preference_extraction | parser | extract filters | user message | never guess missing fields | JSON skeleton | JSON only | — | — | nulls, not guesses |
| tool_selection | agent | pick one tool | user message | one tool, no invented ids | mapping rules | JSON only | — | tool descriptions | — |
| recommendation | assistant | present ranked list | tool results | no invented hotels/prices | field list | numbered list | plain English | recommend_hotels output | count excluded hotels |
| budget_search | assistant | budget-first list | tool results | never show over-budget as fitting | — | cheapest first | plain English | recommend_hotels output | state excluded count |
| comparison | assistant | compare 2–3 hotels | tool results | "—" for unknown values | table columns | table + paragraph | plain English | aspects + details tools | say what is unknown |
| rag_qa | assistant | answer from evidence | RAG docs | answer only from evidence | "I don't have a verified answer" | 1–2 sentences | plain English | search_hotels output | admit when evidence is missing |
| explanation | assistant | explain the ranking | factor scores | say "not recorded", never 0 | factor list | one factor per line | plain words | recommender score_* columns | weights stated |
| missing_info | assistant | ask for one thing | known prefs | one question only | example questions | one question | plain English | — | — |
| follow_up | assistant | offer next step | last answer | never offer booking/payment | allowed offers | one line | plain English | — | — |

## Versioning

- Bump the version + date in a template's header whenever its
  wording changes. Keep the old wording in git history, not in the
  file.
- `ollama_system.md` is loaded by `src/hotel_assistant/agent.py`
  at import; if the file is missing the agent falls back to the
  inline copy in that module, so a deployment that does not ship
  `prompts/` still works.
- The other nine templates are reference prompts for the agent's
  turns and for the frontend's canned questions; they are not loaded
  as code yet. Wiring a template into the LLM call is a future step
  and must not change the rule-based backend's behaviour.
