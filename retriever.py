import os
import json
import numpy as np
import networkx as nx
from sentence_transformers import SentenceTransformer, CrossEncoder
from sklearn.metrics.pairwise import cosine_similarity
from rank_bm25 import BM25Okapi
from langchain_groq import ChatGroq


class Retriever:
    def __init__(self, chunks_path="chunks.json", imports_path="imports.json"):
        # Load chunks and imports
        with open(chunks_path, "r", encoding="utf-8") as f:
            self.chunks = json.load(f)
        with open(imports_path, "r", encoding="utf-8") as f:
            imports = json.load(f)

        # Build import graph (with safe parsing)
        self.graph = nx.DiGraph()
        for file_path, import_list in imports.items():
            self.graph.add_node(file_path)
            for imp in import_list:
                parts = imp.split()
                module = None
                if "from" in parts:
                    idx = parts.index("from")
                    if idx + 1 < len(parts):
                        module = parts[idx + 1]
                elif "import" in parts:
                    idx = parts.index("import")
                    if idx + 1 < len(parts):
                        module = parts[idx + 1]
                if not module:
                    continue
                module_path = module.replace(".", "/") + ".py"
                for existing in imports.keys():
                    normalized = existing.replace("\\", "/")
                    if normalized.endswith(module_path):
                        self.graph.add_edge(file_path, existing)
                        break

        # Prepare text + indexes
        self.texts = [f"{c['name']}\n{c['content']}" for c in self.chunks]
        self.embedder = SentenceTransformer("all-MiniLM-L6-v2")
        self.reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
        self.embeddings = self.embedder.encode(self.texts, show_progress_bar=False)

        tokenized = [t.lower().split() for t in self.texts]
        self.bm25 = BM25Okapi(tokenized)

        # Build symbol index
        self.symbol_index = {}
        for idx, chunk in enumerate(self.chunks):
            name = chunk["name"]
            self.symbol_index.setdefault(name.lower(), []).append(idx)
            if "." in name:
                short = name.split(".")[-1].lower()
                self.symbol_index.setdefault(short, []).append(idx)

        # Model name (change here if you want a different Groq model)
        self.model_name = "openai/gpt-oss-120b"

    # ---------- Retrieval ----------

    def _keyword_ids(self, query, top_k=10):
        scores = self.bm25.get_scores(query.lower().split())
        return list(np.argsort(-scores)[:top_k])

    def _semantic_ids(self, query, top_k=10):
        q_emb = self.embedder.encode([query])
        scores = cosine_similarity(q_emb, self.embeddings)[0]
        return list(np.argsort(-scores)[:top_k])

    def _symbol_ids(self, query):
        words = query.lower().split()
        ids = []
        for w in words:
            clean = w.strip("?,.:;()[]{}'\"")
            if clean in self.symbol_index:
                ids.extend(self.symbol_index[clean])
        return ids

    def _hybrid_ids(self, query, top_k=10):
        keyword_ids = self._keyword_ids(query, top_k=10)
        semantic_ids = self._semantic_ids(query, top_k=10)
        symbol_ids = self._symbol_ids(query)

        rrf = {}
        for rank, idx in enumerate(keyword_ids):
            rrf[idx] = rrf.get(idx, 0) + 1 / (60 + rank + 1)
        for rank, idx in enumerate(semantic_ids):
            rrf[idx] = rrf.get(idx, 0) + 1 / (60 + rank + 1)
        for rank, idx in enumerate(symbol_ids):
            rrf[idx] = rrf.get(idx, 0) + 2 / (60 + rank + 1)

        ranked = sorted(rrf.items(), key=lambda x: -x[1])[:top_k]
        return [idx for idx, _ in ranked]

    def _rerank(self, query, candidate_ids, top_k=3):
        if not candidate_ids:
            return []
        pairs = [(query, self.texts[idx]) for idx in candidate_ids]
        scores = self.reranker.predict(pairs)
        ranked = sorted(zip(candidate_ids, scores), key=lambda x: -x[1])[:top_k]
        return [idx for idx, _ in ranked]

    def _expand(self, chunk_indices, max_extra=3):
        original_files = {self.chunks[idx]["file"] for idx in chunk_indices}
        extra = []
        for idx in chunk_indices:
            file_path = self.chunks[idx]["file"]
            if file_path in self.graph:
                for neighbor in self.graph.successors(file_path):
                    if neighbor in original_files:
                        continue
                    for i, c in enumerate(self.chunks):
                        if c["file"] == neighbor and i not in extra:
                            extra.append(i)
                            break
            if len(extra) >= max_extra:
                break
        return extra

    def retrieve(self, query, top_k=3):
        """Full pipeline: hybrid → rerank → expand."""
        candidates = self._hybrid_ids(query, top_k=10)
        top_ids = self._rerank(query, candidates, top_k=top_k)
        extra_ids = self._expand(top_ids, max_extra=3)

        all_ids = top_ids + extra_ids
        return [
            {
                "name": self.chunks[i]["name"],
                "type": self.chunks[i]["type"],
                "file": self.chunks[i]["file"],
                "start_line": self.chunks[i]["start_line"],
                "end_line": self.chunks[i]["end_line"],
                "content": self.chunks[i]["content"],
            }
            for i in all_ids
        ]

    # ---------- Prompt Building ----------

    def _build_context(self, chunks):
        parts = []
        for i, c in enumerate(chunks, 1):
            parts.append(
                f"[{i}] File: {c['file']}\n"
                f"    {c['type']}: {c['name']}\n"
                f"    Lines {c['start_line']}-{c['end_line']}\n"
                f"    ```\n{c['content']}\n    ```"
            )
        return "\n\n".join(parts)

    def _build_prompt(self, query, chunks):
        context = self._build_context(chunks)
        return f"""You are a code assistant. Answer the question using ONLY the context below.
Every claim you make must cite a specific file and line number in this format: (file.py, lines X-Y).
If the answer is not in the context, say "I don't have enough information."

Context:
{context}

Question: {query}

Answer:"""

    # ---------- Generation ----------

    def generate_answer(self, query, chunks):
        """Generate an answer (non-streaming) with quality gate."""
        if not chunks:
            return "I don't have enough information to answer this question."

        prompt = self._build_prompt(query, chunks)
        llm = ChatGroq(
            api_key=os.environ.get("GROQ_API_KEY"),
            model=self.model_name,
        )
        response = llm.invoke(prompt)
        return response.content

    def stream_answer(self, query, chunks):
        """Stream an answer token by token, with quality gate."""
        if not chunks:
            yield "I don't have enough information to answer this question."
            return

        prompt = self._build_prompt(query, chunks)
        llm = ChatGroq(
            api_key=os.environ.get("GROQ_API_KEY"),
            model=self.model_name,
            streaming=True,
        )
        for chunk in llm.stream(prompt):
            if chunk.content:
                yield chunk.content


# Global cache: tenant_id → Retriever instance
_retriever_cache = {}


def get_retriever(tenant_id=None):
    """Get the retriever for a tenant. Falls back to default chunks."""
    if tenant_id and tenant_id not in _retriever_cache:
        chunks_path = f"chunks_{tenant_id}.json"
        imports_path = f"imports_{tenant_id}.json"
        if os.path.exists(chunks_path):
            _retriever_cache[tenant_id] = Retriever(chunks_path, imports_path)
        else:
            if "default" not in _retriever_cache:
                _retriever_cache["default"] = Retriever()
            return _retriever_cache["default"]

    return _retriever_cache.get(tenant_id) or _retriever_cache.get("default")