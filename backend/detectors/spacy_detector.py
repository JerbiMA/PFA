"""
spaCy-based PII Detector
Uses spaCy NER models to detect named entities: persons, organizations, locations.
"""
import spacy
from config import DEFAULT_SPACY_MODEL

# ---------------------------------------------------------------------------
# Load spaCy model (loaded once at module level for performance)
# ---------------------------------------------------------------------------
_nlp = None

# Mapping from spaCy entity labels to our PII categories
SPACY_LABEL_MAP = {
    "PER": "NOM",
    "PERSON": "NOM",
    "ORG": "ORGANISATION",
    "LOC": "LIEU",
    "GPE": "LIEU",
    "MISC": "AUTRE",
}

# Words to explicitly ignore (titles, generic nouns)
IGNORE_WORDS = {
    "monsieur", "madame", "m.", "mme", "dr", "dr.", "pr", "pr.", 
    "dossier", "dossier client", "client", "cliente", "patient", "patiente",
    "le", "la", "les", "un", "une", "des",
    "telephone", "téléphone", "tel", "tél", "gsm"
}


def _get_nlp():
    """Lazy-load the spaCy model."""
    global _nlp
    if _nlp is None:
        try:
            _nlp = spacy.load(DEFAULT_SPACY_MODEL)
            print(f"[spaCy] Model '{DEFAULT_SPACY_MODEL}' loaded successfully.")
        except OSError:
            raise RuntimeError(
                f"spaCy model '{DEFAULT_SPACY_MODEL}' not found. "
                f"Install it with: python -m spacy download {DEFAULT_SPACY_MODEL}"
            )
    return _nlp


def detect(text: str) -> list[dict]:
    """
    Detect named entities in text using spaCy NER.

    Returns:
        List of dicts, each with:
            - "text": entity text
            - "type": mapped PII category (NOM, ORGANISATION, LIEU, AUTRE)
            - "start": start char index
            - "end": end char index
            - "source": "spacy"
            - "strategy": None (decided later by Ollama)
    """
    nlp = _get_nlp()
    doc = nlp(text)
    entities = []

    for ent in doc.ents:
        # Skip explicitly ignored words (case-insensitive)
        if ent.text.strip().lower() in IGNORE_WORDS:
            continue

        pii_type = SPACY_LABEL_MAP.get(ent.label_, None)
        if pii_type is None:
            continue  # Skip entity types we don't care about

        entities.append({
            "text": ent.text.strip(),
            "type": pii_type,
            "start": ent.start_char,
            "end": ent.end_char,
            "source": "spacy",
            "strategy": None,  # Will be decided by the Ollama model
        })

    return entities
