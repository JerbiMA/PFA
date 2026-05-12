"""
PII Anonymizer / Pseudonymizer
Processes text by replacing detected PII according to the strategy decided
by the Ollama model (or default fallback):
    - anonymise  → replaces with [TYPE_REDACTED]
    - pseudonymise → replaces with sequential tags (e.g., USER001, TELEPHONE001)
"""
from config import REDACTION_LABELS


class Anonymizer:
    """
    Processes text by applying anonymisation or pseudonymisation per entity.
    Maintains a consistent mapping so the same real value always maps to
    the same fake value within a single document.
    """

    def __init__(self):
        # Mapping: real_value → fake_value (for pseudonymisation consistency)
        self._pseudo_map: dict[str, str] = {}
        # Counter per type for redaction labels
        self._redact_counters: dict[str, int] = {}
        # Counter per type for pseudonym labels
        self._pseudo_counters: dict[str, int] = {}

    def _get_redaction_label(self, pii_type: str) -> str:
        """Generate a numbered redaction label like [NOM_REDACTED_1]."""
        count = self._redact_counters.get(pii_type, 0) + 1
        self._redact_counters[pii_type] = count
        base_label = REDACTION_LABELS.get(pii_type, f"[{pii_type}_REDACTED]")
        # Remove the trailing ] and add counter
        return base_label.replace("]", f"_{count}]")

    def _get_pseudonym(self, real_value: str, pii_type: str) -> str:
        """
        Generate a consistent identifier for a given real value.
        Same real value always returns the same identifier (e.g. USER001).
        """
        if real_value in self._pseudo_map:
            return self._pseudo_map[real_value]

        prefix = "USER" if pii_type == "NOM" else pii_type
        count = self._pseudo_counters.get(prefix, 0) + 1
        self._pseudo_counters[prefix] = count
        
        fake_value = f"{prefix}{count:03d}"
        self._pseudo_map[real_value] = fake_value
        return fake_value

    def process(self, text: str, entities: list[dict]) -> dict:
        """
        Apply anonymisation/pseudonymisation to the text based on entity strategies.

        Args:
            text: Original text
            entities: List of entity dicts (must be sorted by start position)
                      Each entity must have: text, type, start, end, strategy

        Returns:
            Dictionary with:
                - "processed_text": text with PII replaced
                - "mapping": list of replacements made
                - "stats": summary statistics
        """
        if not entities:
            return {
                "processed_text": text,
                "mapping": [],
                "stats": {"total": 0, "anonymised": 0, "pseudonymised": 0},
            }

        # Sort entities by start position (descending) to replace from end to start
        # This preserves character positions during replacement
        sorted_entities = sorted(entities, key=lambda e: e["start"], reverse=True)

        processed = text
        mapping = []
        stats = {"total": 0, "anonymised": 0, "pseudonymised": 0}

        for entity in sorted_entities:
            original = entity["text"]
            strategy = entity.get("strategy", "pseudonymise")
            pii_type = entity.get("type", "AUTRE")
            start = entity.get("start", 0)
            end = entity.get("end", 0)

            if strategy == "anonymise":
                replacement = self._get_redaction_label(pii_type)
                stats["anonymised"] += 1
            else:
                replacement = self._get_pseudonym(original, pii_type)
                stats["pseudonymised"] += 1

            stats["total"] += 1

            # Replace in text (use position if available, otherwise string replace)
            if start > 0 or end > 0:
                processed = processed[:start] + replacement + processed[end:]
            else:
                processed = processed.replace(original, replacement, 1)

            mapping.append({
                "original": original,
                "replacement": replacement,
                "type": pii_type,
                "strategy": strategy,
                "reason": entity.get("reason", ""),
            })

        # Reverse mapping to get chronological order
        mapping.reverse()

        return {
            "processed_text": processed,
            "mapping": mapping,
            "stats": stats,
        }

    def reset(self):
        """Reset mappings for a new document."""
        self._pseudo_map.clear()
        self._redact_counters.clear()
        self._pseudo_counters.clear()
