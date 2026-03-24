import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

@patch("app.api.routes.call", new_callable=AsyncMock)
def test_get_documents(mock_call):
    mock_call.return_value = []
    r = client.get("/api/v1/documents")
    assert r.status_code == 200

@patch("app.api.routes.call", new_callable=AsyncMock)
def test_get_stats(mock_call):
    mock_call.return_value = {"total_documents": 3, "total_chunks": 45, "index_size": 45}
    r = client.get("/api/v1/stats")
    assert r.status_code == 200
    assert r.json()["total_documents"] == 3

@patch("app.api.routes.call", new_callable=AsyncMock)
def test_ask(mock_call):
    mock_call.return_value = {"answer": "AWS is a cloud provider.", "sources": [], "session_id": "abc"}
    r = client.post("/api/v1/ask", json={"query": "What is AWS?", "session_id": "abc"})
    assert r.status_code == 200
    assert "answer" in r.json()

@patch("app.api.routes.call", new_callable=AsyncMock)
def test_search(mock_call):
    mock_call.return_value = [{"doc_name": "test.pdf", "text": "sample", "score": 0.9}]
    r = client.post("/api/v1/search", json={"query": "cloud computing"})
    assert r.status_code == 200

@patch("app.api.routes.call", new_callable=AsyncMock)
def test_ner(mock_call):
    mock_call.return_value = {"ORG": ["Amazon"], "PERSON": ["Jeff Bezos"]}
    r = client.post("/api/v1/ner", json={"text": "Jeff Bezos founded Amazon."})
    assert r.status_code == 200

@patch("app.api.routes.call", new_callable=AsyncMock)
def test_new_session(mock_call):
    mock_call.return_value = {"session_id": "test-session-id"}
    r = client.post("/api/v1/sessions")
    assert r.status_code == 200
