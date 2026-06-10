"""
Ollama LLM-based PII Detector
Uses a local LLM (via Ollama) for contextual PII detection.
The model also decides per-entity whether to anonymise or pseudonymise.
"""
import json
import requests
from config import OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT

# ---------------------------------------------------------------------------
# Prompt template — instructs the model to detect PII and choose strategy
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """Tu es un expert en protection des données personnelles (RGPD).
Analyse le texte fourni et identifie TOUTES les informations personnelles identifiables (PII).

Pour CHAQUE entité détectée, tu dois :
1. Extraire le texte exact tel qu'il apparaît dans le document
2. Classifier son type parmi : NOM, EMAIL, TELEPHONE, ADRESSE, CIN, PASSEPORT, IBAN, CARTE_BANCAIRE, DATE_NAISSANCE, IP, ORGANISATION, LIEU, AUTRE
3. Décider la stratégie de traitement :
   - "anonymise" : pour les données hautement sensibles qui doivent être supprimées irréversiblement (NIR, IBAN, cartes bancaires, données médicales, mots de passe, etc.)
   - "pseudonymise" : pour les données qui peuvent être remplacées par des valeurs fictives cohérentes afin de préserver la lisibilité du document (noms, prénoms, villes, organisations, emails, téléphones, etc.)

Réponds UNIQUEMENT avec un JSON valide, sans texte avant ni après.
Format de réponse :
{
  "entities": [
    {
      "text": "texte exact trouvé",
      "type": "TYPE_PII",
      "strategy": "anonymise ou pseudonymise",
      "reason": "courte justification du choix"
    }
  ]
}

Si aucune PII n'est trouvée, réponds : {"entities": []}
"""


def _call_ollama(text: str) -> dict | None:
    """
    Send text to Ollama API and get PII analysis response.

    Returns:
        Parsed JSON response or None if the call fails.
    """
    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": f"Analyse ce texte et détecte les PII :\n\n{text}",
                "system": SYSTEM_PROMPT,
                "stream": False,
                "options": {
                    "temperature": 0.1,  # Low temperature for deterministic output
                    "num_predict": 2048,
                },
            },
            timeout=OLLAMA_TIMEOUT,
        )
        response.raise_for_status()
        result = response.json()
        raw_response = result.get("response", "")

        # Try to parse JSON from the response
        # Sometimes the model wraps it in markdown code blocks
        cleaned = raw_response.strip()
        if cleaned.startswith("```"):
            # Remove markdown code fences
            lines = cleaned.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            cleaned = "\n".join(lines)

        return json.loads(cleaned)

    except requests.exceptions.ConnectionError:
        print("[Ollama] Connection refused — is Ollama running on "
              f"{OLLAMA_BASE_URL}?")
        return None
    except requests.exceptions.Timeout:
        print("[Ollama] Request timed out.")
        return None
    except json.JSONDecodeError as e:
        print(f"[Ollama] Failed to parse JSON response: {e}")
        print(f"[Ollama] Raw response: {raw_response[:500]}")
        return None
    except Exception as e:
        print(f"[Ollama] Unexpected error: {e}")
        return None


def _find_entity_position(text: str, entity_text: str, used_positions: set) -> tuple:
    """
    Find the character position of an entity in the text,
    avoiding positions already used by previous entities.
    """
    start = 0
    while True:
        pos = text.find(entity_text, start)
        if pos == -1:
            return -1, -1
        if pos not in used_positions:
            used_positions.add(pos)
            return pos, pos + len(entity_text)
        start = pos + 1


def detect(text: str) -> list[dict]:
    """
    Detect PII using Ollama LLM with contextual analysis.
    The model also decides the anonymisation/pseudonymisation strategy per entity.

    Returns:
        List of dicts, each with:
            - "text": entity text
            - "type": PII category
            - "start": start char index (best-effort match)
            - "end": end char index
            - "source": "ollama"
            - "strategy": "anonymise" or "pseudonymise" (decided by the model)
            - "reason": model's justification for the strategy choice
    """
    # Split long texts into chunks to stay within model context limits
    max_chunk_size = 3000
    chunks = []
    for i in range(0, len(text), max_chunk_size):
        chunks.append((i, text[i:i + max_chunk_size]))

    all_entities = []

    for offset, chunk in chunks:
        result = _call_ollama(chunk)
        if result is None:
            continue

        raw_entities = result.get("entities", [])
        used_positions = set()

        for ent in raw_entities:
            entity_text = ent.get("text", "")
            if not entity_text:
                continue

            # Find position in the chunk, then adjust for global offset
            local_start, local_end = _find_entity_position(
                chunk, entity_text, used_positions
            )

            if local_start == -1:
                # Entity text not found verbatim — still include it
                # with approximate position
                local_start = 0
                local_end = 0

            # Validate strategy
            strategy = ent.get("strategy", "pseudonymise")
            if strategy not in ("anonymise", "pseudonymise"):
                strategy = "pseudonymise"

            all_entities.append({
                "text": entity_text,
                "type": ent.get("type", "AUTRE"),
                "start": offset + local_start,
                "end": offset + local_end,
                "source": "ollama",
                "strategy": strategy,
                "reason": ent.get("reason", ""),
            })

    return all_entities


def is_available() -> bool:
    """Check if Ollama is running and the configured model is available."""
    try:
        resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        resp.raise_for_status()
        models = [m["name"] for m in resp.json().get("models", [])]
        # Check if model name matches (with or without :latest tag)
        available = any(
            OLLAMA_MODEL in m for m in models
        )
        if not available:
            print(f"[Ollama] Model '{OLLAMA_MODEL}' not found. "
                  f"Available models: {models}")
        return available
    except Exception:
        return False
