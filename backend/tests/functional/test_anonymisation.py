"""
Test fonctionnel — Anonymisation
Vérifie que les données hautement sensibles sont supprimées de manière irréversible
(remplacées par des labels [TYPE_REDACTED]).
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from unittest.mock import patch
from anonymizers.anonymizer import Anonymizer


class TestAnonymisationUnitaire:
    """Tests directs de la classe Anonymizer pour la stratégie 'anonymise'."""

    def test_anonymise_remplace_par_redacted(self):
        """Vérifie que les entités anonymisées sont remplacées par [TYPE_REDACTED_N]."""
        anonymizer = Anonymizer()
        text = "Mon CIN est 12345678 et mon IBAN est TN5910002000."
        entities = [
            {"text": "12345678", "type": "CIN", "start": 12, "end": 20,
             "source": "regex", "strategy": "anonymise"},
            {"text": "TN5910002000", "type": "IBAN", "start": 38, "end": 50,
             "source": "regex", "strategy": "anonymise"},
        ]

        result = anonymizer.process(text, entities)

        assert "12345678" not in result["processed_text"]
        assert "TN5910002000" not in result["processed_text"]
        assert "[CIN_REDACTED_1]" in result["processed_text"]
        assert "[IBAN_REDACTED_1]" in result["processed_text"]

    def test_anonymise_incremente_compteur(self):
        """Vérifie que les labels sont numérotés séquentiellement."""
        anonymizer = Anonymizer()
        text = "IP: 192.168.1.1, autre IP: 10.0.0.1."
        entities = [
            {"text": "192.168.1.1", "type": "IP", "start": 4, "end": 15,
             "source": "regex", "strategy": "anonymise"},
            {"text": "10.0.0.1", "type": "IP", "start": 27, "end": 35,
             "source": "regex", "strategy": "anonymise"},
        ]

        result = anonymizer.process(text, entities)

        assert "[IP_REDACTED_1]" in result["processed_text"]
        assert "[IP_REDACTED_2]" in result["processed_text"]

    def test_anonymise_stats_correctes(self):
        """Vérifie les statistiques pour la stratégie anonymise."""
        anonymizer = Anonymizer()
        text = "CIN: 12345678, IBAN: TN5910002000."
        entities = [
            {"text": "12345678", "type": "CIN", "start": 5, "end": 13,
             "source": "regex", "strategy": "anonymise"},
            {"text": "TN5910002000", "type": "IBAN", "start": 21, "end": 33,
             "source": "regex", "strategy": "anonymise"},
        ]

        result = anonymizer.process(text, entities)

        assert result["stats"]["anonymised"] == 2
        assert result["stats"]["pseudonymised"] == 0
        assert result["stats"]["total"] == 2

    def test_anonymise_irreversible_dans_mapping(self):
        """Vérifie que le mapping contient bien la stratégie 'anonymise'."""
        anonymizer = Anonymizer()
        text = "Mon CIN est 12345678."
        entities = [
            {"text": "12345678", "type": "CIN", "start": 12, "end": 20,
             "source": "regex", "strategy": "anonymise"},
        ]

        result = anonymizer.process(text, entities)

        assert len(result["mapping"]) == 1
        assert result["mapping"][0]["strategy"] == "anonymise"
        assert result["mapping"][0]["original"] == "12345678"


class TestAnonymisationAPI:
    """Tests de l'anonymisation via l'API Flask."""

    @patch("app.ollama_detector")
    def test_api_anonymise_donnees_sensibles(self, mock_ollama, client):
        """Vérifie que l'API anonymise correctement les données envoyées."""
        mock_ollama.is_available.return_value = False

        response = client.post("/upload", data={
            "text": "Mon adresse IP est 192.168.1.100 et mon CIN est 12345678."
        })

        assert response.status_code == 200
        json_data = response.get_json()

        # Le texte traité ne doit plus contenir les données sensibles
        assert "192.168.1.100" not in json_data["processed_text"]

        # Des entités avec stratégie 'anonymise' doivent exister
        anonymised = [e for e in json_data["entities"] if e["strategy"] == "anonymise"]
        assert len(anonymised) >= 1
