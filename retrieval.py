"""Local TF-IDF passage retrieval with type balancing.
Filings and transcripts are not crowded out by repetitive recent news."""
from functools import lru_cache
from sklearn.feature_extraction.text import TfidfVectorizer
from collections import defaultdict

@lru_cache(maxsize=16)
def index(texts):
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), strip_accents="unicode", token_pattern=r"(?u)\b\w+\b")
    try:
        return vectorizer, vectorizer.fit_transform(texts)
    except ValueError:
        return None, None

def doc_type(d):
    """Explicit type fields first, else infer from the passage ID (filing / transcript / news)."""
    t = d.get("type") or d.get("source_type")
    if t:
        return t
    pid = str(d.get("id", "")).lower()
    for key in ("filing", "transcript", "news"):
        if key in pid:
            return key
    return "other"

def search(documents, query, k=5):
    """Type-balanced retrieval: top 2 hits per document type, then fill remaining slots by score.
    Ties break on passage ID so repeat runs are deterministic."""
    if not documents:
        return []
    vectorizer, matrix = index(tuple(d["text"] for d in documents))
    if vectorizer is None:
        return []
    scores = (matrix @ vectorizer.transform([query]).T).toarray().ravel()
    ranked = sorted((i for i in range(len(documents)) if scores[i] > 0),
                    key=lambda i: (-scores[i], str(documents[i].get("id", ""))))
    balanced, per_type = [], defaultdict(int)
    for i in ranked:  # pass 1: at most 2 per type, so no type crowds out the others
        t = doc_type(documents[i])
        if per_type[t] < 2:
            per_type[t] += 1
            balanced.append(i)
    taken = set(balanced)
    fill = [i for i in ranked if i not in taken]  # pass 2: remaining slots by score
    # Selection keeps the balanced picks first. Sorting before slicing would let higher-scoring news evict them.
    chosen = (balanced + fill)[:k]
    chosen.sort(key=lambda i: (-scores[i], str(documents[i].get("id", ""))))  # presentation order only
    return [documents[i] for i in chosen]
