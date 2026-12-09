from unittest.mock import MagicMock, patch

import pytest

from tiny_rag.rag import TinyRAG


@pytest.fixture
def mock_openai():
    with patch('tiny_rag.rag.OpenAI') as mock:
        client_instance = MagicMock()
        mock.return_value = client_instance
        yield client_instance

def test_cosine_similarity(mock_openai):
    rag = TinyRAG(db_path="dummy.json")
    # Exact match
    assert abs(rag._cosine_similarity([1.0, 0.0], [1.0, 0.0]) - 1.0) < 1e-6
    # Orthogonal
    assert abs(rag._cosine_similarity([1.0, 0.0], [0.0, 1.0]) - 0.0) < 1e-6

def test_retrieve(mock_openai):
    # Setup mock embedding
    mock_response = MagicMock()
    mock_response.data = [MagicMock(embedding=[1.0, 0.0])]
    mock_openai.embeddings.create.return_value = mock_response
    
    rag = TinyRAG(db_path="dummy.json")
    rag.db = [
        {"text": "A", "embedding": [1.0, 0.0]}, # Perfect match
        {"text": "B", "embedding": [0.0, 1.0]}  # No match
    ]
    
    results = rag.retrieve("test query", top_k=1)
    assert len(results) == 1
    assert results[0] == "A"
