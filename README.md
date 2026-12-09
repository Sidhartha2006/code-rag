\# Code RAG — Ask Questions About Any Python Codebase



A production-style Retrieval-Augmented Generation (RAG) system that lets you chat with any Python repository. Upload a ZIP of code, ask questions in plain English, and get answers with \*\*exact file paths and line numbers\*\*.



!\[Status](https://img.shields.io/badge/status-working-brightgreen)

!\[Python](https://img.shields.io/badge/python-3.10+-blue)

!\[FastAPI](https://img.shields.io/badge/FastAPI-0.100+-teal)



\---



\## What It Does



You upload a Python project as a ZIP. The system:



1\. \*\*Parses\*\* every `.py` file using tree-sitter (an AST-based parser)

2\. \*\*Chunks\*\* the code by function, method, and class — not by character count

3\. \*\*Indexes\*\* each chunk with embeddings, BM25 keywords, and symbol names

4\. \*\*Builds\*\* an import graph so related files can be fetched together

5\. \*\*Retrieves\*\* the most relevant code when you ask a question

6\. \*\*Reranks\*\* the results with a cross-encoder

7\. \*\*Generates\*\* an answer using an LLM, with citations to specific files and lines



\*\*Example query:\*\* \*"How does login work?"\*



\*\*Example answer:\*\*

> The `login` function creates a new `UserService` object and forwards the credentials to its `authenticate` method, returning the username on success or `None` on failure (`test\_repo/auth.py`, lines 3-5). The `UserService.authenticate` method performs a simple check: if the password equals "pass123", it returns the username; otherwise it returns `None` (`test\_repo/services/user\_service.py`, lines 1-6).



Every claim is backed by a specific file and line number.



\---



\## Features



\### Code Understanding

\- \*\*AST-based chunking\*\* — splits code by functions/classes, not characters

\- \*\*Method tracking\*\* — labels methods with their parent class (`UserService.authenticate`)

\- \*\*Import extraction\*\* — tracks which files depend on which



\### Hybrid Retrieval (3 search methods)

\- \*\*BM25 keyword search\*\* — finds exact word matches

\- \*\*Semantic search\*\* — finds meaning matches via embeddings (`all-MiniLM-L6-v2`)

\- \*\*Symbol search\*\* — instant lookup by function/class name

\- \*\*RRF fusion\*\* — merges all three ranked lists fairly



\### Smart Reranking \& Expansion

\- \*\*Cross-encoder rerank\*\* — re-scores top candidates with `ms-marco-MiniLM-L-6-v2`

\- \*\*Import graph expansion\*\* — fetches related code from imported files

\- \*\*Quality gate\*\* — refuses to answer if no relevant chunks are found



\### Production Features

\- \*\*JWT authentication\*\* — users register, login, get tokens

\- \*\*Multi-tenant isolation\*\* — each user's data is stored separately

\- \*\*SSE streaming\*\* — answers appear word by word

\- \*\*Per-tenant uploads\*\* — anyone can upload their own repo



\### Frontend

\- \*\*ChatGPT-style UI\*\* — dark mode, sidebar, streaming

\- \*\*Chat history\*\* — saved in browser localStorage

\- \*\*Slide sidebar\*\* — collapse/expand the sidebar

\- \*\*Sources panel\*\* — every answer shows its citations

\- \*\*Login / signup screen\*\*



\---



\## Architecture



