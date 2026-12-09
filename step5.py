import json
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

# Load chunks
with open("chunks.json", "r", encoding="utf-8") as f:
    chunks = json.load(f)

print(f"Loaded {len(chunks)} chunks\n")

# Load the embedding model
print("Loading embedding model...")
embedder = SentenceTransformer("all-MiniLM-L6-v2")
print("Model loaded\n")

# Prepare text for each chunk
texts = [f"{c['name']}\n{c['content']}" for c in chunks]

# Embed all chunks
print("Embedding chunks...")
embeddings = embedder.encode(texts, show_progress_bar=True)
print(f"Created {len(embeddings)} embeddings, each of size {embeddings.shape[1]}\n")


def semantic_search(query, top_k=3):
    """Find chunks whose meaning is closest to the query."""
    query_emb = embedder.encode([query])
    scores = cosine_similarity(query_emb, embeddings)[0]
    ranked = np.argsort(-scores)[:top_k]
    return [(float(scores[i]), chunks[i]) for i in ranked]


queries = [
    "verify user credentials",
    "check if password is correct",
    "start the application",
    "user login system",
]

for q in queries:
    print(f"\n=== Query: '{q}' ===")
    results = semantic_search(q)
    for score, chunk in results:
        print(f"  Score {score:.3f}: [{chunk['type']}] {chunk['name']} in {chunk['file']}")