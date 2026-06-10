"""
Entity Merger
Merges and deduplicates PII entities detected by regex, spaCy, and Ollama.
Resolves overlapping spans and assigns final strategies.
"""

# Default strategy mapping for entities detected by regex/spaCy
# (used when Ollama is unavailable or didn't detect the entity)
DEFAULT_STRATEGIES = {
    # Highly sensitive → anonymise
    "NIR": "anonymise",
    "CIN": "anonymise",
    "PASSEPORT": "anonymise",
    "IBAN": "anonymise",
    "CARTE_BANCAIRE": "anonymise",
    "IP": "anonymise",
    # Structural / readable → pseudonymise
    "NOM": "pseudonymise",
    "EMAIL": "pseudonymise",
    "TELEPHONE": "pseudonymise",
    "ADRESSE": "pseudonymise",
    "DATE_NAISSANCE": "pseudonymise",
    "ORGANISATION": "pseudonymise",
    "LIEU": "pseudonymise",
    "GENRE": "pseudonymise",
    "AUTRE": "pseudonymise",
}


def _spans_overlap(a: dict, b: dict) -> bool:
    """Check if two entity spans overlap."""
    return a["start"] < b["end"] and b["start"] < a["end"]


def _merge_overlapping(entity_a: dict, entity_b: dict) -> dict:
    """
    Merge two overlapping entities.
    Prefers Ollama results (has strategy), then spaCy, then regex.
    Keeps the longer text span.
    """
    # Priority: ollama > regex > spacy
    source_priority = {"ollama": 3, "regex": 2, "spacy": 1}
    priority_a = source_priority.get(entity_a["source"], 0)
    priority_b = source_priority.get(entity_b["source"], 0)

    if priority_a >= priority_b:
        winner = entity_a
        loser = entity_b
    else:
        winner = entity_b
        loser = entity_a

    # Use the longer span
    if len(loser["text"]) > len(winner["text"]):
        winner["text"] = loser["text"]
        winner["start"] = min(winner["start"], loser["start"])
        winner["end"] = max(winner["end"], loser["end"])

    # If winner has no strategy, inherit from loser or use default
    if winner.get("strategy") is None:
        winner["strategy"] = loser.get("strategy") or \
            DEFAULT_STRATEGIES.get(winner["type"], "pseudonymise")

    # Track all sources that detected this entity
    sources = set()
    if "sources" in winner:
        sources.update(winner["sources"])
    else:
        sources.add(winner["source"])
    if "sources" in loser:
        sources.update(loser["sources"])
    else:
        sources.add(loser["source"])
    winner["sources"] = list(sources)

    return winner


def merge_entities(
    regex_entities: list[dict],
    spacy_entities: list[dict],
    ollama_entities: list[dict],
) -> list[dict]:
    """
    Merge entities from all three detectors.

    Steps:
        1. Combine all entity lists
        2. Sort by start position
        3. Merge overlapping spans (prefer higher-priority sources)
        4. Assign default strategy where missing
        5. Return deduplicated, sorted list

    Returns:
        List of merged, deduplicated entity dicts, sorted by start position.
    """
    all_entities = regex_entities + spacy_entities + ollama_entities

    if not all_entities:
        return []

    # Sort by start position, then by length (longer first)
    all_entities.sort(key=lambda e: (e["start"], -(e["end"] - e["start"])))

    # Merge overlapping entities
    merged = [all_entities[0]]

    for entity in all_entities[1:]:
        last = merged[-1]

        if _spans_overlap(last, entity):
            # Merge overlapping entities
            merged[-1] = _merge_overlapping(last, entity)
        else:
            merged.append(entity)

    # Assign default strategies where still missing
    for entity in merged:
        if entity.get("strategy") is None:
            entity["strategy"] = DEFAULT_STRATEGIES.get(
                entity["type"], "pseudonymise"
            )

    # Final sort by start position
    merged.sort(key=lambda e: e["start"])

    return merged
