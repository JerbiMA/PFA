"""
Fixtures globales pour pytest.
"""
import sys
import os
import pytest

# Ajouter le répertoire backend au sys.path pour les imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import app as flask_app


@pytest.fixture
def app():
    """Créer une instance de l'application Flask pour les tests."""
    flask_app.config["TESTING"] = True
    return flask_app


@pytest.fixture
def client(app):
    """Client de test Flask pour simuler des requêtes HTTP."""
    return app.test_client()


@pytest.fixture
def sample_text_fr():
    """Texte français contenant plusieurs types de PII."""
    return (
        "Bonjour, je suis Mohamed Ben Ali, né le 15/03/1990. "
        "Mon email est mohamed.ali@email.com et mon numéro est +216 55 123 456. "
        "J'habite au 12 rue de la Liberté, Tunis. "
        "Mon CIN est 12345678 et mon IBAN est TN59 1000 2000 3000 4000 5000. "
        "Mon adresse IP est 192.168.1.100."
    )


@pytest.fixture
def sample_entities():
    """Liste d'entités PII simulées pour les tests d'anonymisation."""
    return [
        {"text": "Mohamed Ben Ali", "type": "NOM", "start": 18, "end": 33,
         "source": "spacy", "strategy": "pseudonymise"},
        {"text": "15/03/1990", "type": "DATE_NAISSANCE", "start": 41, "end": 51,
         "source": "regex", "strategy": "pseudonymise"},
        {"text": "mohamed.ali@email.com", "type": "EMAIL", "start": 67, "end": 88,
         "source": "regex", "strategy": "pseudonymise"},
        {"text": "+216 55 123 456", "type": "TELEPHONE", "start": 108, "end": 123,
         "source": "regex", "strategy": "pseudonymise"},
        {"text": "12345678", "type": "CIN", "start": 168, "end": 176,
         "source": "regex", "strategy": "anonymise"},
        {"text": "TN59 1000 2000 3000 4000 5000", "type": "IBAN", "start": 195, "end": 224,
         "source": "regex", "strategy": "anonymise"},
        {"text": "192.168.1.100", "type": "IP", "start": 249, "end": 262,
         "source": "regex", "strategy": "anonymise"},
    ]
