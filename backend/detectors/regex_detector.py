"""
Regex-based PII Detector
Detects structured PII using regular expressions: emails, phone numbers,
national IDs (NIR), IBANs, credit cards, dates of birth, IP addresses.
"""
import re


# ---------------------------------------------------------------------------
# Regex patterns for Tunisia & international PII
# ---------------------------------------------------------------------------
PATTERNS = {
    "EMAIL": re.compile(
        r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"
    ),
    "CIN": re.compile(
        r"(?:\b111\d{5}\b|\b(?![234579]\d{7})\d{8}\b)"
    ),
    "TELEPHONE": re.compile(
        r"(?<!\d)"
        r"(?:"
        r"(?:\+216|00216)\s*(?:\d{2}[\s.\-]?){3}\d{2}"  # Tunisia intl
        r"|"
        r"\b[234579]\d{7}\b"  # Tunisia local (8 digits)
        r"|"
        r"\+(?:[0-9][\s.\-]?){6,14}[0-9]"  # International
        r")"
        r"(?!\d)"
    ),
    "PASSEPORT": re.compile(
        r"\b[A-Z]{1,2}\d{6,8}\b"
    ),
    "ADRESSE": re.compile(
        r"\b(?:rue|avenue|av\.?|boulevard|bd\.?|route|route\s+nationale|rn)\s+"
        r"[A-Za-zÀ-ÖØ-öø-ÿ'\-\s]{3,}\b",
        re.IGNORECASE
    ),
    "IBAN": re.compile(
        r"\b[A-Z]{2}\d{2}[\s]?\d{4}[\s]?\d{4}[\s]?\d{4}[\s]?\d{4}[\s]?\d{0,4}\b"
    ),
    "CARTE_BANCAIRE": re.compile(
        r"\b(?:\d{4}[\s\-]?){3}\d{4}\b"
    ),
    "DATE_NAISSANCE": re.compile(
        r"\b(?:"
        r"\d{1,2}[/\-\.]\d{1,2}[/\-\.]\d{2,4}"  # DD/MM/YYYY or DD-MM-YY
        r"|"
        r"\d{2,4}[/\-\.]\d{1,2}[/\-\.]\d{1,2}"  # YYYY-MM-DD
        r"|"
        r"\d{1,2}\s+(?:janvier|février|mars|avril|mai|juin|juillet|"
        r"août|septembre|octobre|novembre|décembre)\s+\d{4}"  # 12 mars 1990
        r")\b",
        re.IGNORECASE
    ),
    "IP": re.compile(
        r"\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}"
        r"(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b"
    ),
    "GENRE": re.compile(
        r"(?i)\b(?:homme|femme|masculin|f[eé]minin|sexe\s*:\s*[mf]|monsieur|madame|m\.|mme)\b"
    ),
}


def detect(text: str) -> list[dict]:
    """
    Scan text for PII using regex patterns.

    Returns:
        List of dicts, each with:
            - "text": matched string
            - "type": PII category (EMAIL, TELEPHONE, etc.)
            - "start": start char index
            - "end": end char index
            - "source": "regex"
            - "strategy": default strategy (set later by merger/ollama)
    """
    entities = []

    for pii_type, pattern in PATTERNS.items():
        for match in pattern.finditer(text):
            entities.append({
                "text": match.group().strip(),
                "type": pii_type,
                "start": match.start(),
                "end": match.end(),
                "source": "regex",
                "strategy": None,  # Will be decided by the Ollama model
            })

    return entities
