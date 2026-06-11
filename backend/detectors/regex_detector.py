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
        r"\b[234579](?:[\s.\-]?\d){7}\b"  # Tunisia local (8 digits with optional spaces)
        r"|"
        r"\+(?:[0-9][\s.\-]?){6,14}[0-9]"  # International
        r")"
        r"(?!\d)"
    ),
    "PASSEPORT": re.compile(
        r"\b[A-Z]{1,2}\d{7}\b"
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


def _luhn_check(number_str: str) -> bool:
    """Validate a number string using the Luhn algorithm (ISO/IEC 7812)."""
    digits = [int(d) for d in number_str if d.isdigit()]
    if len(digits) < 13:
        return False
    digits.reverse()
    total = 0
    for i, d in enumerate(digits):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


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
            matched_text = match.group().strip()

            # Filter false positives for credit card numbers using Luhn check
            if pii_type == "CARTE_BANCAIRE":
                clean = matched_text.replace(" ", "").replace("-", "")
                if not _luhn_check(clean):
                    continue

            entities.append({
                "text": matched_text,
                "type": pii_type,
                "start": match.start(),
                "end": match.end(),
                "source": "regex",
                "strategy": None,  # Will be decided by the Ollama model
            })

    # Post-process: Remove CINs that overlap with DATE_NAISSANCE
    # (Since some dates like 15031990 match the 8-digit CIN pattern)
    dates = [e for e in entities if e["type"] == "DATE_NAISSANCE"]
    filtered_entities = []
    for e in entities:
        if e["type"] == "CIN":
            overlap = False
            for d in dates:
                if max(e["start"], d["start"]) < min(e["end"], d["end"]):
                    overlap = True
                    break
            if overlap:
                continue
        filtered_entities.append(e)

    return filtered_entities
