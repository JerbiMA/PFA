"""
Configuration for the PII Detection & Anonymization application.
"""
import os

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
OUTPUT_FOLDER = os.path.join(BASE_DIR, "outputs")

# Create folders if they don't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# ---------------------------------------------------------------------------
# Flask
# ---------------------------------------------------------------------------
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload size

# ---------------------------------------------------------------------------
# spaCy
# ---------------------------------------------------------------------------
SPACY_MODEL_FR = "fr_core_news_md"
SPACY_MODEL_EN = "en_core_web_md"
DEFAULT_SPACY_MODEL = SPACY_MODEL_FR  # French-first

# ---------------------------------------------------------------------------
# Ollama
# ---------------------------------------------------------------------------
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "mistral"  # or "llama3"
OLLAMA_TIMEOUT = 120  # seconds

# ---------------------------------------------------------------------------
# PII Categories
# ---------------------------------------------------------------------------
PII_CATEGORIES = {
    "NOM": "Nom de personne",
    "EMAIL": "Adresse email",
    "TELEPHONE": "Numéro de téléphone",
    "ADRESSE": "Adresse postale",
    "NIR": "Numéro de sécurité sociale (NIR)",
    "IBAN": "Numéro IBAN",
    "CARTE_BANCAIRE": "Numéro de carte bancaire",
    "DATE_NAISSANCE": "Date de naissance",
    "IP": "Adresse IP",
    "ORGANISATION": "Nom d'organisation",
    "LIEU": "Lieu / Ville / Pays",
    "GENRE": "Genre / Sexe",
    "AUTRE": "Autre donnée sensible",
}

# ---------------------------------------------------------------------------
# Anonymization labels (used in anonymisation mode)
# ---------------------------------------------------------------------------
REDACTION_LABELS = {cat: f"[{cat}_REDACTED]" for cat in PII_CATEGORIES}
