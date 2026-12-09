import json
import numpy as np
from sentence_transformers import SentenceTransformer, CrossEncoder
from sklearn.metrics.pairwise import cosine_similarity
from rank_bm25 import BM25Okapi

# Load chunks
with open("chunks.json", "r", encoding="utf-8") as f:
    chunks = json.load(f)
print(f"Loaded {len(chunks)} chunks\n")

# Load both models
print("Loading embedding model...")
embedder = SentenceTransformer("all-MiniLM-L6-v2")
print("Loading reranker...")
reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
print("Models loaded\n")

# Prepare text + embeddings + BM25
texts = [f"{c['name']}\n{c['content']}" for c in chunks]
embeddings = embedder.encode(texts, show_progress_bar=True)
tokenized = [t.lower().split() for t in texts]
bm25 = BM25Okapi(tokenized)
print()


def keyword_search_ids(query, top_k=10):
    scores = bm25.get_scores(query.lower().split())
    return list(np.argsort(-scores)[:top_k])


def semantic_search_ids(query, top_k=10):
    query_emb = embedder.encode([query])
    scores = cosine_similarity(query_emb, embeddings)[0]
    return list(np.argsort(-scores)[:top_k])


def hybrid_search_ids(query, top_k=10):
    """RRF merge of keyword + semantic."""
    keyword_ids = keyword_search_ids(query, top_k=10)
    semantic_ids = semantic_search_ids(query, top_k=10)

    rrf_scores = {}
    for rank, idx in enumerate(keyword_ids):
        rrf_scores[idx] = rrf_scores.get(idx, 0) + 1 / (60 + rank + 1)
    for rank, idx in enumerate(semantic_ids):
        rrf_scores[idx] = rrf_scores.get(idx, 0) + 1 / (60 + rank + 1)

    ranked = sorted(rrf_scores.items(), key=lambda x: -x[1])[:top_k]
    return [idx for idx, _ in ranked]


def rerank(query, candidate_ids, top_k=3):
    """Use cross-encoder to re-score candidates."""
    pairs = [(query, texts[idx]) for idx in candidate_ids]
    scores = reranker.predict(pairs)

    ranked = sorted(zip(candidate_ids, scores), key=lambda x: -x[1])[:top_k]
    return [(float(score), chunks[idx]) for idx, score in ranked]


# Test queries
queries = [
    "login",
    "verify user credentials",
    "start the app",
    "UserService",
    "how does authentication work",
]

for q in queries:
    print(f"\n=== Query: '{q}' ===")
    print("--- Hybrid only (top 3) ---")
    hybrid_ids = hybrid_search_ids(q, top_k=3)
    for idx in hybrid_ids:
        print(f"  {chunks[idx]['name']}")

    print("--- Hybrid + Rerank (top 3) ---")
    candidates = hybrid_search_ids(q, top_k=10)
    reranked = rerank(q, candidates, top_k=3)
    for score, chunk in reranked:
        print(f"  Score {score:.3f}: {chunk['name']}")