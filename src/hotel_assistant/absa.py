"""Baseline ABSA module (importable).

Keyword aspect extraction + transparent lexicon sentiment with negation
handling. This is the reference baseline; the fine-tuned BERT model
(Colab notebook 06) is compared against it.
"""
import re
from collections import defaultdict

ASPECTS = {
    'food':        ['food', 'meal', 'breakfast', 'dinner', 'lunch', 'taste',
                    'restaurant', 'dining', 'delicious', 'menu', 'cuisine'],
    'cleanliness': ['clean', 'dirty', 'hygiene', 'neat', 'spotless', 'filthy',
                    'dust', 'washroom', 'bathroom', 'smell', 'tidy', 'hygienic'],
    'staff':       ['staff', 'service', 'helpful', 'rude', 'polite', 'friendly',
                    'receptionist', 'cooperative', 'hospitality', 'team'],
    'location':    ['location', 'area', 'central', 'nearby', 'close', 'market',
                    'distance', 'access', 'mall', 'centre', 'center'],
    'room':        ['room', 'bed', 'mattress', 'comfortable', 'spacious',
                    'blanket', 'suite', 'stay'],
    'value':       ['price', 'expensive', 'cheap', 'value', 'money', 'worth',
                    'budget', 'deal', 'affordable', 'economical'],
}

POSITIVE = {
    'wonderful': 2, 'excellent': 2, 'amazing': 2, 'exceptional': 2,
    'outstanding': 2, 'fantastic': 2, 'perfect': 2, 'spotless': 2,
    'mesmerizing': 2, 'unforgettable': 2, 'best': 2, 'love': 2,
    'outclass': 2, 'top-notch': 2, 'extraordinary': 2, 'loved': 2,
    'great': 1, 'good': 1, 'nice': 1, 'clean': 1, 'comfortable': 1,
    'pleasant': 1, 'friendly': 1, 'helpful': 1, 'cooperative': 1,
    'spacious': 1, 'neat': 1, 'tidy': 1, 'cozy': 1, 'reasonable': 1,
    'enjoyable': 1, 'memorable': 1, 'elegant': 1, 'like': 1,
}
NEGATIVE = {
    'terrible': -2, 'awful': -2, 'horrible': -2, 'disgusting': -2,
    'worst': -2, 'disappointing': -2, 'disappointed': -2,
    'bad': -1, 'poor': -1, 'dirty': -1, 'rude': -1, 'uncomfortable': -1,
    'unhelpful': -1, 'filthy': -2, 'smelly': -1, 'broken': -1,
    'expensive': -1, 'overpriced': -2, 'noisy': -1, 'small': -1,
}
NEGATIONS = {'not', "n't", 'no', 'never', "wasn't", "isn't", "don't",
             'cant', "can't", 'without', 'lack'}


def clean_text(text):
    text = re.sub(r'\s*\[[^\]]*\]\s*$', '', text or '')
    return text.strip()


def split_sentences(text):
    return [s.strip() for s in re.split(r'[.!?]+', text) if s.strip()]


CLAUSE_SPLIT = re.compile(
    r'\s*\b(?:but|however|although|though|while|whereas|yet|'
    r'lekin|magar|par)\b\s*', re.IGNORECASE)


def split_clauses(sentence):
    """Split on contrast conjunctions so mixed sentiments don't cancel out."""
    parts = [p.strip() for p in CLAUSE_SPLIT.split(sentence) if p.strip()]
    return parts or [sentence]


def lexicon_score(sentence):
    words = re.findall(r"[a-zA-Z']+", sentence.lower())
    total, hits, negate = 0.0, 0, False
    for w in words:
        if w in NEGATIONS:
            negate = True
            continue
        v = POSITIVE.get(w, NEGATIVE.get(w, 0))
        if v:
            total += -v if negate else v
            hits += 1
            negate = False
        elif w not in ('very', 'really', 'quite', 'so', 'too'):
            negate = False
    if not hits:
        return 0.0
    return max(-1.0, min(1.0, total / (hits * 1.5)))


def label(score_0_100):
    if score_0_100 >= 60:
        return 'Positive'
    if score_0_100 >= 40:
        return 'Neutral'
    return 'Negative'


def analyze_review(review_text):
    """One review -> {aspect: {'score': 0-100, 'label': str}}."""
    out = defaultdict(list)
    for s in split_sentences(clean_text(review_text)):
        for clause in split_clauses(s):
            sl = clause.lower()
            matched = [a for a, kws in ASPECTS.items()
                       if any(k in sl for k in kws)] or ['overall']
            sc = lexicon_score(clause)
            for a in matched:
                out[a].append(sc)
    result = {}
    for asp, scores in out.items():
        pts = round((sum(scores) / len(scores) + 1) / 2 * 100, 1)
        result[asp] = {'score': pts, 'label': label(pts),
                       'n_sentences': len(scores)}
    return result


def analyze_hotel(reviews):
    """List of review texts -> aggregated {aspect: {...}} for one hotel."""
    agg = defaultdict(list)
    for text in reviews:
        for asp, info in analyze_review(text).items():
            agg[asp].append(info['score'])
    return {a: {'score': round(sum(v) / len(v), 1),
                'label': label(sum(v) / len(v)),
                'n': len(v)} for a, v in agg.items()}
