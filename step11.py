import json
import numpy as np
import networkx as nx
from sentence_transformers import SentenceTransformer, CrossEncoder
from sklearn.metrics.pairwise import cosine_similarity
from rank_bm25 import BM25Okapi

# Load chunks and imports
with open("chunks.json", "r", encoding="utf-8") as f:
    chunks = json.load(f)
with open("imports.json", "r", encoding="utf-8") as f:
    imports = json.load(f)

print(f"Loaded {len(chunks)} chunks, imports for {len(imports)} files\n")

# Build the import graph (same as step10.py)
G = nx.DiGraph()
for file_path, import_list in imports.items():
    G.add_node(file_path)
    for imp in import_list:
        parts = imp.split()
        if "from" in parts:
            module = parts[parts.index("from") + 1]
        elif "import" in parts:
            module = parts[parts.index("import") + 1]
        else:
            continue
        module_path = module.replace(".", "/") + ".py"
        for existing in imports.keys():
            normalized = existing.replace("\\", "/")
            if normalized.endswith(module_path):
                G.add_edge(file_path, existing)
                break

print(f"Built graph with {G.number_of_nodes()} nodes, {G.number_of_edges()} edges\n")

# Load models
print("Loading models...")
embedder = SentenceTransformer("all-MiniLM-L6-v2")
reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
print("Models loaded\n")

# Prepare search indexes
texts = [f"{c['name']}\n{c['content']}" for c in chunks]
embeddings = embedder.encode(texts, show_progress_bar=True)
tokenized = [t.lower().split() for t in texts]
bm25 = BM25Okapi(tokenized)


def keyword_search_ids(query, top_k=10):
    scores = bm25.get_scores(query.lower().split())
    return list(np.argsort(-scores)[:top_k])


def semantic_search_ids(query, top_k=10):
    query_emb = embedder.encode([query])
    scores = cosine_similarity(query_emb, embeddings)[0]
    return list(np.argsort(-scores)[:top_k])


def hybrid_search_ids(query, top_k=10):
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
    pairs = [(query, texts[idx]) for idx in candidate_ids]
    scores = reranker.predict(pairs)
    ranked = sorted(zip(candidate_ids, scores), key=lambda x: -x[1])[:top_k]
    return [idx for idx, _ in ranked]


def expand_with_graph(chunk_indices, max_extra=3):
    """For each chunk, look at what its file imports and fetch those chunks."""
    original_files = {chunks[idx]["file"] for idx in chunk_indices}
    extra_chunk_ids = []

    for idx in chunk_indices:
        file_path = chunks[idx]["file"]
        # Find files this file imports
        if file_path in G:
            neighbors = list(G.successors(file_path))
            for neighbor in neighbors:
                if neighbor in original_files:
                    continue  # already have it
                # Find chunks from that neighbor file
                for i, c in enumerate(chunks):
                    if c["file"] == neighbor and i not in extra_chunk_ids:
                        extra_chunk_ids.append(i)
                        break  # one per file is enough
        if len(extra_chunk_ids) >= max_extra:
            break

    return extra_chunk_ids


# Test
def full_pipeline(query):
    print(f"\n{'='*60}")
    print(f"Query: {query}")
    print('='*60)

    # Stage 1: hybrid
    candidates = hybrid_search_ids(query, top_k=10)
    print(f"\n[Stage 1] Hybrid retrieved {len(candidates)} candidates")

    # Stage 2: rerank
    top_ids = rerank(query, candidates, top_k=3)
    print(f"[Stage 2] Reranked to top {len(top_ids)} chunks:")
    for idx in top_ids:
        c = chunks[idx]
        print(f"  - [{c['type']}] {c['name']} in {c['file']}")

    # Stage 3: graph expansion
    extra_ids = expand_with_graph(top_ids, max_extra=3)
    print(f"\n[Stage 3] Graph expansion added {len(extra_ids)} related chunks:")
    for idx in extra_ids:
        c = chunks[idx]
        print(f"  - [{c['type']}] {c['name']} in {c['file']}")

    print(f"\n[Final Context: {len(top_ids) + len(extra_ids)} chunks]")
    return top_ids + extra_ids


# Run tests
full_pipeline("how does login work")
full_pipeline("authenticate a user")
full_pipeline("start the app")