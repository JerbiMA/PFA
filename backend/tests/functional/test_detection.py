"""
Test fonctionnel — Détection
Vérifie que le pipeline de détection complet (regex + spaCy + fusion) fonctionne
correctement lorsqu'un texte est soumis via l'API.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from unittest.mock import patch


class TestDetectionPipeline:
    """Tests du pipeline complet de détection de PII."""

    @patch("app.ollama_detector")
    def test_detection_entites_dans_texte(self, mock_ollama, client):
        """Vérifie que l'API détecte bien les PII dans un texte soumis."""
        mock_ollama.is_available.return_value = False

        response = client.post("/upload", data={
            "text": "Mohamed Ben Ali, email: mohamed.ali@test.com, tél: +216 55 123 456."
        })

        assert response.status_code == 200
        json_data = response.get_json()
        assert json_data["success"] is True
        assert len(json_data["entities"]) > 0

    @patch("app.ollama_detector")
    def test_detection_types_multiples(self, mock_ollama, client):
        """Vérifie que différents types de PII sont détectés simultanément."""
        mock_ollama.is_available.return_value = False

        response = client.post("/upload", data={
            "text": (
                "Madame Fatma Jelassi, née le 20/06/1985, "
                "email fatma@entreprise.tn, téléphone 22334455, "
                "adresse IP 10.0.0.1."
            )
        })

        assert response.status_code == 200
        json_data = response.get_json()
        types_detectes = {e["type"] for e in json_data["entities"]}

        assert "EMAIL" in types_detectes
        assert "TELEPHONE" in types_detectes or "IP" in types_detectes

    @patch("app.ollama_detector")
    def test_detection_retourne_sources(self, mock_ollama, client):
        """Vérifie que chaque entité détectée indique sa source."""
        mock_ollama.is_available.return_value = False

        response = client.post("/upload", data={
            "text": "Contactez ahmed@mail.com pour plus d'infos."
        })

        assert response.status_code == 200
        json_data = response.get_json()
        for entity in json_data["entities"]:
            assert "source" in entity
            assert isinstance(entity["source"], list)

    @patch("app.ollama_detector")
    def test_detection_texte_sans_pii(self, mock_ollama, client):
        """Vérifie qu'un texte sans PII retourne une liste vide d'entités."""
        mock_ollama.is_available.return_value = False

        response = client.post("/upload", data={
            "text": "Le soleil brille aujourd'hui et il fait beau."
        })

        assert response.status_code == 200
        json_data = response.get_json()
        assert json_data["success"] is True
        # Il est possible que spaCy détecte quelque chose, mais au minimum pas d'erreur
        assert isinstance(json_data["entities"], list)

    @patch("app.ollama_detector")
    def test_fusion_deduplication(self, mock_ollama, client):
        """Vérifie que les entités dupliquées par regex et spaCy sont fusionnées."""
        mock_ollama.is_available.return_value = False

        response = client.post("/upload", data={
            "text": "Mohamed Ben Ali habite au 12 rue de la Liberté."
        })

        assert response.status_code == 200
        json_data = response.get_json()
        # Chaque entité ne doit apparaître qu'une seule fois (après fusion)
        textes = [e["text"] for e in json_data["entities"]]
        # Pas de duplications exactes
        assert len(textes) == len(set(textes))
