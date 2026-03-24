import httpx
from .config import settings

BASE = f"{settings.NLP_SERVICE_URL}/api/v1/nlp"

async def call(method: str, path: str, **kwargs):
    async with httpx.AsyncClient(timeout=120.0) as client:
        r = await getattr(client, method)(f"{BASE}{path}", **kwargs)
        r.raise_for_status()
        return r.json()
