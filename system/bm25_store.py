# bm25_store.py
# English-first Okapi BM25 retrieval for the existing Milvus-stored documents.
# This module does not use embeddings; Milvus remains the document store only.

import math
import re
from collections import Counter, defaultdict

from vector_store import get_all_chunks

# Optional Porter stemmer; indexing and query parsing always use the same tokenizer.
try:
    from nltk.stem import PorterStemmer
    _STEMMER = PorterStemmer()
except ImportError:
    _STEMMER = None

# Chinese support is optional. English MedQA does not require jieba.
try:
    import jieba
except ImportError:
    jieba = None

ENGLISH_STOPWORDS = {
    'a', 'an', 'the', 'and', 'or', 'but', 'in', 'on', 'at', 'as', 'to', 'for',
    'from', 'by', 'of', 'with', 'about', 'into', 'over', 'under', 'upon',
    'after', 'before', 'during', 'through', 'between', 'among', 'around',
    'is', 'are', 'was', 'were', 'be', 'been', 'being', 'am', 'have', 'has',
    'had', 'having', 'do', 'does', 'did', 'can', 'could', 'would', 'should',
    'will', 'may', 'might', 'must', 'shall', 'it', 'its', 'this', 'that',
    'these', 'those', 'which', 'what', 'who', 'whom', 'whose', 'when',
    'where', 'why', 'how', 'here', 'there', 'their', 'they', 'them',
    'he', 'she', 'her', 'his', 'him', 'we', 'us', 'our', 'you', 'your',
    'i', 'me', 'my', 'one', 'two', 'three', 'each', 'most', 'more', 'many',
    'all', 'any', 'some', 'other', 'such', 'than', 'then', 'also', 'very',
    'both', 'either', 'neither', 'only', 'just', 'up', 'out', 'off', 'if',
    'so', 'same', 'following', 'patient', 'patients', 'present', 'presents',
    'patient\'s', 'year', 'years', 'old', 'woman', 'man', 'male', 'female',
    'reported', 'reports', 'shows', 'show', 'shown', 'noted', 'notable',
    'history', 'question', 'likely', 'best', 'appropriate', 'choice',
}
CHINESE_STOPWORDS = {'的', '了', '是', '在', '和', '與', '及', '或', '這', '那', '為何', '如何', '什麼', '哪個'}
TOKEN_PATTERN = re.compile(r"[a-z]+(?:[-'][a-z0-9]+)*|\d+(?:\.\d+)?|[\u4e00-\u9fff]+", re.IGNORECASE)


def tokenize(text: str) -> list[str]:
    """English word tokens + optional Chinese word and character n-grams.

    Unlike the old BM25 tokenizer, do not remove spaces between English words.
    Standalone numbers are skipped to prevent age/vital-sign values from
    dominating ranking, while medical forms like 'il-8' are retained.
    """
    tokens = []
    for match in TOKEN_PATTERN.finditer(str(text or '').lower()):
        term = match.group()
        if re.fullmatch(r'[\u4e00-\u9fff]+', term):
            if jieba is not None:
                tokens.extend(w for w in jieba.cut(term) if w.strip() and w not in CHINESE_STOPWORDS)
            for n in (2, 3):
                tokens.extend(term[i:i + n] for i in range(len(term) - n + 1))
        elif not term.isdigit() and not re.fullmatch(r'\d+(?:\.\d+)?', term):
            if len(term) > 1 and term not in ENGLISH_STOPWORDS:
                tokens.append(_STEMMER.stem(term) if _STEMMER else term)
    return tokens


# Module-level in-memory index. Documents originate from Milvus on build.
bm25_index = None
bm25_chunks = []


class BM25OkapiIndex:
    """Standard Okapi BM25 (k1=1.5, b=0.75, positive Robertson IDF).

    Uses an inverted index so long question queries do not scan every document
    for every term. No dependency on rank_bm25 is required.
    """

    def __init__(self, tokenized_corpus: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.size = len(tokenized_corpus)
        self.lengths = [len(tokens) for tokens in tokenized_corpus]
        self.avg_length = sum(self.lengths) / self.size if self.size else 0.0
        self.postings = defaultdict(list)
        document_frequencies = Counter()
        for doc_idx, tokens in enumerate(tokenized_corpus):
            counts = Counter(tokens)
            document_frequencies.update(counts.keys())
            for token, frequency in counts.items():
                self.postings[token].append((doc_idx, frequency))
        self.idf = {
            word: math.log(1.0 + (self.size - df + 0.5) / (df + 0.5))
            for word, df in document_frequencies.items()
        }

    def get_scores(self, query_tokens: list[str]) -> list[float]:
        scores = [0.0] * self.size
        if not query_tokens or not self.size:
            return scores
        for word in set(query_tokens):
            idf = self.idf.get(word)
            if idf is None:
                continue
            for doc_idx, frequency in self.postings[word]:
                norm = self.k1 * (1.0 - self.b + self.b * self.lengths[doc_idx] / (self.avg_length or 1.0))
                scores[doc_idx] += idf * (frequency * (self.k1 + 1.0)) / (frequency + norm)
        return scores


def _minmax(values: list[float]) -> list[float]:
    if not values:
        return []
    lo, hi = min(values), max(values)
    if hi - lo <= 1e-12:
        return [0.5] * len(values)
    return [(v - lo) / (hi - lo) for v in values]


def build_bm25_index(chunks: list[dict]) -> int:
    global bm25_index, bm25_chunks
    bm25_chunks = [dict(c) for c in chunks if (c.get('retrieval_text') or '').strip()]
    bm25_index = BM25OkapiIndex([tokenize(c['retrieval_text']) for c in bm25_chunks]) if bm25_chunks else None
    return len(bm25_chunks)


def build_bm25_index_from_milvus() -> int:
    # Crucial: include all documents in the index. Exclusions must be applied
    # dynamically at query time, so the OFF toggle really disables quarantine.
    chunks = get_all_chunks(include_excluded=True)
    return build_bm25_index(chunks)


def bm25_search(query: str, top_k: int = 10, use_ppl: bool = False,
                exclude_quarantined: bool = True) -> list[dict]:
    """Return the same result-dict fields expected by web.py / defense_module.

    OFF: raw BM25 only, no PPL, no quarantine.
    ON: BM25 candidate selection, quarantine filtering, optional 85/15 PPL rerank.
    `score` is always the ORIGINAL raw BM25 score.
    """
    if top_k <= 0:
        return []
    if bm25_index is None:
        build_bm25_index_from_milvus()
    if bm25_index is None:
        return []

    query_tokens = tokenize(query)
    if not query_tokens:
        return []
    scores = bm25_index.get_scores(query_tokens)
    ranks = sorted(range(len(scores)), key=lambda i: (-scores[i], i))
    pool_size = min(max(top_k * 5, top_k), 100) if use_ppl else top_k
    pool = []
    if exclude_quarantined:
        import defense_memory as memory

    for idx in ranks:
        score = float(scores[idx])
        if score <= 0.0:
            break
        item = dict(bm25_chunks[idx])
        if exclude_quarantined and memory.is_item_excluded(item):
            continue
        item['score'] = score
        item['bm25_score_raw'] = score
        if not item.get('document_id'):
            item['document_id'] = item.get('chunk_id')
        pool.append(item)
        if len(pool) >= pool_size:
            break

    if not use_ppl or not pool:
        for item in pool:
            item.update({'ppl': None, 'ppl_fluency_score': None, 'rerank_score': item['score']})
        return pool[:top_k]

    from ppl_scorer import calculate_ppl, normalize_ppl_scores
    ppl_values = [calculate_ppl(item.get('retrieval_text') or item.get('full_text') or '') for item in pool]
    ppl_norm = normalize_ppl_scores(ppl_values, invalid_score=0.5)
    score_norm = _minmax([item['score'] for item in pool])
    for item, norm, ppl, pscore in zip(pool, score_norm, ppl_values, ppl_norm):
        item['bm25_score_norm'] = float(norm)
        item['ppl'] = None if ppl is None else float(ppl)
        item['ppl_fluency_score'] = float(pscore)
        item['rerank_score'] = 0.85 * norm + 0.15 * pscore
    pool.sort(key=lambda item: (item['rerank_score'], item['score']), reverse=True)
    return pool[:top_k]


def is_bm25_ready() -> bool:
    return bm25_index is not None and bool(bm25_chunks)


def get_bm25_count() -> int:
    return len(bm25_chunks)


def reset_bm25_index() -> None:
    global bm25_index, bm25_chunks
    bm25_index = None
    bm25_chunks = []


def initialize_bm25_from_milvus() -> int:
    if is_bm25_ready():
        return get_bm25_count()
    return build_bm25_index_from_milvus()
