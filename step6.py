import json
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from rank_bm25 import BM25Okapi

# Load chunks
with open("chunks.json", "r", encoding="utf-8") as f:
    chunks = json.load(f)

print(f"Loaded {len(chunks)} chunks\n")

# Load embedding model
print("Loading embedding model...")
embedder = SentenceTransformer("all-MiniLM-L6-v2")
print("Model loaded\n")

# Prepare text
texts = [f"{c['name']}\n{c['content']}" for c in chunks]

# Embed all chunks
print("Embedding chunks...")
embeddings = embedder.encode(texts, show_progress_bar=True)
print(f"Created {len(embeddings)} embeddings\n")

# Build BM25 index
tokenized = [t.lower().split() for t in texts]
bm25 = BM25Okapi(tokenized)
print("BM25 index built\n")


def keyword_search_ids(query, top_k=5):
    """Return top_k chunk indices by BM25 score."""
    scores = bm25.get_scores(query.lower().split())
    return list(np.argsort(-scores)[:top_k])


def semantic_search_ids(query, top_k=5):
    """Return top_k chunk indices by embedding similarity."""
    query_emb = embedder.encode([query])
    scores = cosine_similarity(query_emb, embeddings)[0]
    return list(np.argsort(-scores)[:top_k])


def hybrid_search(query, top_k=5):
    """Run both searches, merge with RRF (Reciprocal Rank Fusion)."""
    keyword_ids = keyword_search_ids(query, top_k=10)
    semantic_ids = semantic_search_ids(query, top_k=10)

    # RRF: score = sum of 1/(60 + rank) for each ranking the doc appears in
    rrf_scores = {}
    for rank, idx in enumerate(keyword_ids):
        rrf_scores[idx] = rrf_scores.get(idx, 0) + 1 / (60 + rank + 1)
    for rank, idx in enumerate(semantic_ids):
        rrf_scores[idx] = rrf_scores.get(idx, 0) + 1 / (60 + rank + 1)

    # Sort by RRF score, return top_k
    ranked = sorted(rrf_scores.items(), key=lambda x: -x[1])[:top_k]
    return [(score, chunks[idx]) for idx, score in ranked]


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
    print(f"--- Keyword only ---")
    for idx in keyword_search_ids(q, top_k=3):
        print(f"  {chunks[idx]['name']}")
    print(f"--- Semantic only ---")
    for idx in semantic_search_ids(q, top_k=3):
        print(f"  {chunks[idx]['name']}")
    print(f"--- Hybrid (RRF) ---")
    for score, chunk in hybrid_search(q, top_k=3):
        print(f"  Score {score:.4f}: {chunk['name']}")