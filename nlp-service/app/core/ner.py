import spacy
from .config import settings

_nlp = None

def _get_nlp():
    global _nlp
    if _nlp is None:
        _nlp = spacy.load(settings.SPACY_MODEL)
    return _nlp

ENTITY_TYPES = {"PERSON", "ORG", "GPE", "DATE", "MONEY", "PRODUCT", "LAW", "EVENT"}

def extract_entities(text: str) -> dict[str, list[str]]:
    nlp = _get_nlp()
    doc = nlp(text[:5000])
    entities: dict[str, list[str]] = {}
    for ent in doc.ents:
        if ent.label_ in ENTITY_TYPES:
            entities.setdefault(ent.label_, [])
            if ent.text not in entities[ent.label_]:
                entities[ent.label_].append(ent.text)
    return entities
