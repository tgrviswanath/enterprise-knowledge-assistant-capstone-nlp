import pytest
from app.core.ingestor import chunk_text
from app.core.ner import extract_entities
from app.core.summarizer import summarize
from app.core.session import create_session, add_turn, get_history
from app.core.knowledge_base import ingest_document, search, get_stats

SAMPLE_TEXT = """
Amazon Web Services provides cloud computing services globally.
Jeff Bezos founded Amazon in Seattle in 1994.
The company reported revenue of $500 billion in fiscal year 2023.
AWS offers services including EC2, S3, and Lambda.
Microsoft and Google are major competitors in the cloud market.
"""

def test_chunk_text():
    chunks = chunk_text("word " * 1000, chunk_size=100, overlap=20)
    assert len(chunks) > 1
    assert all(len(c) > 0 for c in chunks)

def test_ner_extracts_entities():
    entities = extract_entities(SAMPLE_TEXT)
    assert isinstance(entities, dict)
    # Should find at least ORG or PERSON
    assert len(entities) > 0

def test_summarize_short_text():
    result = summarize(SAMPLE_TEXT, num_sentences=2)
    assert isinstance(result, str)
    assert len(result) > 0

def test_summarize_already_short():
    short = "This is a short sentence."
    result = summarize(short, num_sentences=5)
    assert result == short

def test_session_memory():
    sid = create_session()
    add_turn(sid, "user", "Hello")
    add_turn(sid, "assistant", "Hi there!")
    history = get_history(sid)
    assert len(history) == 2
    assert history[0]["role"] == "user"
    assert history[1]["role"] == "assistant"

def test_ingest_and_search():
    text = b"The quick brown fox jumps over the lazy dog. Machine learning is transforming industries."
    result = ingest_document(text, "test.txt")
    assert result["chunks"] >= 1
    stats = get_stats()
    assert stats["total_documents"] >= 1

def test_search_returns_results():
    ingest_document(b"Artificial intelligence and deep learning are revolutionizing NLP tasks.", "ai.txt")
    results = search("artificial intelligence")
    assert isinstance(results, list)
