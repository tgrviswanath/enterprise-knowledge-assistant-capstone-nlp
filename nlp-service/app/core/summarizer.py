from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import re
from .config import settings

_model = None

def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(settings.EMBED_MODEL)
    return _model

def summarize(text: str, num_sentences: int = 5) -> str:
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if len(s.strip()) > 20]
    if len(sentences) <= num_sentences:
        return " ".join(sentences)

    model = _get_model()
    embeddings = model.encode(sentences, convert_to_numpy=True)
    centroid = np.mean(embeddings, axis=0, keepdims=True)
    scores = cosine_similarity(embeddings, centroid).flatten()

    top_indices = sorted(np.argsort(scores)[-num_sentences:])
    return " ".join(sentences[i] for i in top_indices)
