import uuid
from datetime import datetime

_sessions: dict[str, dict] = {}

def create_session() -> str:
    sid = str(uuid.uuid4())
    _sessions[sid] = {"created_at": datetime.now().isoformat(), "history": []}
    return sid

def get_session(sid: str) -> dict | None:
    return _sessions.get(sid)

def add_turn(sid: str, role: str, content: str):
    if sid not in _sessions:
        _sessions[sid] = {"created_at": datetime.now().isoformat(), "history": []}
    _sessions[sid]["history"].append({
        "role": role,
        "content": content,
        "timestamp": datetime.now().isoformat(),
    })

def get_history(sid: str) -> list[dict]:
    return _sessions.get(sid, {}).get("history", [])

def list_sessions() -> list[dict]:
    return [
        {"session_id": sid, "created_at": s["created_at"], "turns": len(s["history"])}
        for sid, s in _sessions.items()
    ]
