import json
import os

import numpy as np
from openai import OpenAI


class TinyRAG:
    def __init__(self, db_path: str = "knowledge.json"):
        self.client = OpenAI()
        self.db_path = db_path
        # Database schema: [{"text": "content", "embedding": [0.1, 0.2, ...]}]
        self.db: list[dict] = self._load_db()

    def _load_db(self) -> list[dict]:
        if os.path.exists(self.db_path):
            with open(self.db_path, "r") as f:
                return json.load(f)
        return []

    def _save_db(self):
        with open(self.db_path, "w") as f:
            json.dump(self.db, f)

    def _get_embedding(self, text: str) -> list[float]:
        response = self.client.embeddings.create(
            input=text,
            model="text-embedding-3-small"
        )
        return response.data[0].embedding

    def ingest(self, text: str):
        """Add a new document to the knowledge base."""
        print(f"Ingesting: {text[:50]}...")
        embedding = self._get_embedding(text)
        self.db.append({"text": text, "embedding": embedding})
        self._save_db()

    def _cosine_similarity(self, a: list[float], b: list[float]) -> float:
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

    def retrieve(self, query: str, top_k: int = 2) -> list[str]:
        """Find the most relevant documents for a query."""
        if not self.db:
            return []
            
        query_embedding = self._get_embedding(query)
        
        # Calculate similarity for all docs
        scored_docs = []
        for doc in self.db:
            score = self._cosine_similarity(query_embedding, doc["embedding"])
            scored_docs.append((score, doc["text"]))
            
        # Sort by highest score first
        scored_docs.sort(reverse=True, key=lambda x: x[0])
        return [text for _, text in scored_docs[:top_k]]

    def ask(self, query: str) -> str:
        """Answer a query using Retrieval-Augmented Generation."""
        context_docs = self.retrieve(query)
        context_text = "\n\n---\n\n".join(context_docs)
        
        prompt = f"""
        Answer the user's question using ONLY the provided context.
        If the context does not contain the answer, say "I don't know based on the provided context."
        
        Context:
        {context_text}
        """
        
        response = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": query}
            ]
        )
        return response.choices[0].message.content
