"""
Test fonctionnel — Pseudonymisation
Vérifie que les données identifiantes sont remplacées par des valeurs fictives
cohérentes (USER001, EMAIL001, etc.) et que la réversibilité fonctionne.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from unittest.mock import patch
from anonymizers.anonymizer import Anonymizer


class TestPseudonymisationUnitaire:
    """Tests directs de la classe Anonymizer pour la stratégie 'pseudonymise'."""

    def test_pseudonymise_remplace_par_identifiant(self):
        """Vérifie que les entités pseudonymisées sont remplacées par des IDs."""
        anonymizer = Anonymizer()
        text = "Mohamed Ben Ali habite Tunis."
        entities = [
            {"text": "Mohamed Ben Ali", "type": "NOM", "start": 0, "end": 15,
             "source": "spacy", "strategy": "pseudonymise"},
            {"text": "Tunis", "type": "LIEU", "start": 23, "end": 28,
             "source": "spacy", "strategy": "pseudonymise"},
        ]

        result = anonymizer.process(text, entities)

        assert "Mohamed Ben Ali" not in result["processed_text"]
        assert "Tunis" not in result["processed_text"]
        assert "USER001" in result["processed_text"]
        assert "LIEU001" in result["processed_text"]

    def test_pseudonymise_coherent(self):
        """Vérifie que la même valeur est toujours remplacée par le même pseudonyme."""
        anonymizer = Anonymizer()
        text = "Mohamed appelle Mohamed pour confirmer."
        entities = [
            {"text": "Mohamed", "type": "NOM", "start": 0, "end": 7,
             "source": "spacy", "strategy": "pseudonymise"},
            {"text": "Mohamed", "type": "NOM", "start": 16, "end": 23,
             "source": "spacy", "strategy": "pseudonymise"},
        ]

        result = anonymizer.process(text, entities)

        # Les deux occurrences doivent avoir le même pseudonyme
        mapping_mohamed = [m for m in result["mapping"] if m["original"] == "Mohamed"]
        replacements = {m["replacement"] for m in mapping_mohamed}
        assert len(replacements) == 1  # Même remplacement pour les deux

    def test_pseudonymise_stats_correctes(self):
        """Vérifie les statistiques pour la stratégie pseudonymise."""
        anonymizer = Anonymizer()
        text = "Email: test@test.com, tél: 55123456."
        entities = [
            {"text": "test@test.com", "type": "EMAIL", "start": 7, "end": 20,
             "source": "regex", "strategy": "pseudonymise"},
            {"text": "55123456", "type": "TELEPHONE", "start": 27, "end": 35,
             "source": "regex", "strategy": "pseudonymise"},
        ]

        result = anonymizer.process(text, entities)

        assert result["stats"]["pseudonymised"] == 2
        assert result["stats"]["anonymised"] == 0

    def test_pseudonymise_mapping_complet(self):
        """Vérifie que le mapping contient l'original, le remplacement et le type."""
        anonymizer = Anonymizer()
        text = "Ahmed travaille ici."
        entities = [
            {"text": "Ahmed", "type": "NOM", "start": 0, "end": 5,
             "source": "spacy", "strategy": "pseudonymise"},
        ]

        result = anonymizer.process(text, entities)

        assert len(result["mapping"]) == 1
        m = result["mapping"][0]
        assert m["original"] == "Ahmed"
        assert m["replacement"] == "USER001"
        assert m["type"] == "NOM"
        assert m["strategy"] == "pseudonymise"

    def test_reset_remet_compteurs_a_zero(self):
        """Vérifie que reset() remet les compteurs et mappings à zéro."""
        anonymizer = Anonymizer()
        text = "Ahmed est là."
        entities = [
            {"text": "Ahmed", "type": "NOM", "start": 0, "end": 5,
             "source": "spacy", "strategy": "pseudonymise"},
        ]

        result1 = anonymizer.process(text, entities)
        assert "USER001" in result1["processed_text"]

        anonymizer.reset()

        result2 = anonymizer.process(text, entities)
        assert "USER001" in result2["processed_text"]  # Recommence à 001


class TestPseudonymisationReverse:
    """Tests de la réversibilité de la pseudonymisation via l'API /reverse."""

    @patch("app.ollama_detector")
    def test_reverse_restaure_texte_original(self, mock_ollama, client):
        """Vérifie que le endpoint /reverse restaure les données pseudonymisées."""
        mock_ollama.is_available.return_value = False

        # 1. D'abord, traiter un texte pour obtenir le mapping
        response = client.post("/upload", data={
            "text": "Mohamed Ben Ali habite rue de la Liberté."
        })
        assert response.status_code == 200
        json_data = response.get_json()

        processed_text = json_data["processed_text"]
        mapping = json_data["mapping"]

        # 2. Ensuite, appeler /reverse pour restaurer
        reverse_response = client.post("/reverse", json={
            "text": processed_text,
            "mapping": mapping
        })

        assert reverse_response.status_code == 200
        reverse_data = reverse_response.get_json()
        assert reverse_data["success"] is True

        # Les données pseudonymisées doivent être restaurées
        restored = reverse_data["restored_text"]
        # Vérifie qu'au moins les pseudonymes (USER001, etc.) ont été remplacés
        pseudo_mappings = [m for m in mapping if m["strategy"] == "pseudonymise"]
        for m in pseudo_mappings:
            assert m["replacement"] not in restored

    def test_reverse_parametres_manquants(self, client):
        """Vérifie qu'une requête sans paramètres retourne une erreur 400."""
        response = client.post("/reverse", json={})
        assert response.status_code == 400

    def test_reverse_ne_restaure_pas_anonymise(self, client):
        """Vérifie que les données anonymisées (REDACTED) ne sont PAS restaurées."""
        mapping = [
            {"original": "12345678", "replacement": "[CIN_REDACTED_1]",
             "type": "CIN", "strategy": "anonymise"},
            {"original": "Ahmed", "replacement": "USER001",
             "type": "NOM", "strategy": "pseudonymise"},
        ]

        response = client.post("/reverse", json={
            "text": "Le client [CIN_REDACTED_1] nommé USER001 est présent.",
            "mapping": mapping
        })

        assert response.status_code == 200
        restored = response.get_json()["restored_text"]

        # L'anonymisé reste tel quel (irréversible)
        assert "[CIN_REDACTED_1]" in restored
        # Le pseudonymisé est restauré
        assert "Ahmed" in restored
        assert "USER001" not in restored
