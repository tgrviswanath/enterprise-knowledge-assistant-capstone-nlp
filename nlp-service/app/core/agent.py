import ollama
from .knowledge_base import search
from .session import add_turn, get_history
from .config import settings

SYSTEM_PROMPT = """You are an enterprise knowledge assistant. Answer questions using ONLY the provided context.
If the context doesn't contain enough information, say so clearly.
Be concise, accurate, and professional."""

def _build_prompt(query: str, context_chunks: list[dict], history: list[dict]) -> list[dict]:
    context = "\n\n".join(
        f"[{c['doc_name']}]\n{c['text']}" for c in context_chunks
    )
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    # Include last 4 turns for context window efficiency
    for turn in history[-4:]:
        messages.append({"role": turn["role"], "content": turn["content"]})

    messages.append({
        "role": "user",
        "content": f"Context:\n{context}\n\nQuestion: {query}"
    })
    return messages

def ask(query: str, session_id: str, doc_id: str = None) -> dict:
    chunks = search(query, doc_id=doc_id)
    history = get_history(session_id)

    if not chunks:
        answer = "No relevant documents found. Please upload documents to the knowledge base first."
        sources = []
    else:
        messages = _build_prompt(query, chunks, history)
        try:
            response = ollama.chat(
                model=settings.OLLAMA_MODEL,
                messages=messages,
            )
            answer = response["message"]["content"]
        except Exception:
            # Fallback: return top chunk text
            answer = f"[Ollama unavailable] Most relevant content:\n\n{chunks[0]['text']}"

        sources = [
            {"doc_name": c["doc_name"], "doc_id": c["doc_id"], "score": round(c["score"], 3)}
            for c in chunks
        ]

    add_turn(session_id, "user", query)
    add_turn(session_id, "assistant", answer)

    return {"answer": answer, "sources": sources, "session_id": session_id}
