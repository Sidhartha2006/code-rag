<div align="center">

# 🧠 tiny-rag

**The absolute minimal implementation of Retrieval-Augmented Generation (RAG) in under 100 lines of Python. Zero bloat. Pure understanding.**

[![PyPI version](https://badge.fury.io/py/tiny-rag.svg)](https://badge.fury.io/py/tiny-rag)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

<br/>

</div>

---

## ✨ Why this exists

Frameworks like LangChain and LlamaIndex are incredibly powerful, but they hide all the magic behind abstractions. If you want to *actually* understand how RAG works, you need to see the raw code.

**tiny-rag** implements a complete RAG system (Embeddings, Vector Search using Cosine Similarity, and LLM Generation) in a single Python file using nothing but `openai` and `numpy`.

### Features
- 📏 **< 100 Lines of Code:** Read `tiny_rag/rag.py`. You will understand RAG in 5 minutes.
- 💾 **Local JSON DB:** No need to spin up a vector database. It saves embeddings to `knowledge.json`.
- 🧮 **Raw Math:** Implements cosine similarity from scratch using `numpy`.

---

## 🚀 Quickstart

### 1. Set your API Key
```bash
export OPENAI_API_KEY="sk-..."
```

### 2. Ingest some text
```bash
tiny-rag ingest "The company secret password is 'superman123'."
tiny-rag ingest "We use PostgreSQL for our main database."
```

### 3. Ask a question
```bash
tiny-rag ask "What is the secret password?"
```
*Output: "The secret password is 'superman123'."*

---

## 🤖 AI Agent Context

See [CLAUDE.md](CLAUDE.md) for contribution guidelines.

---

## 📄 License

MIT © Varun Ruhella. See [LICENSE](LICENSE) for details.

## Who this is for

Tiny RAG is a deliberately small Python implementation for learning how document loading, retrieval, context assembly, and generation fit together. It is a readable reference for students and engineers who want to understand RAG without a large framework.

## Why star this repository

Star this project if you are learning RAG, teaching LLM fundamentals, or want a compact baseline for experiments.
