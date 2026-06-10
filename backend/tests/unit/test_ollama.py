"""
Tests unitaires — Détecteur Ollama (LLM)
Utilise des mocks pour simuler les réponses de l'API Ollama sans nécessiter le serveur.
"""
import sys
import os
import json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from unittest.mock import patch, MagicMock
from detectors.ollama_detector import detect, is_available, _find_entity_position


# ── Réponse simulée typique d'Ollama ──────────────────────────────────────────

MOCK_OLLAMA_RESPONSE = {
    "response": json.dumps({
        "entities": [
            {
                "text": "Mohamed Ben Ali",
                "type": "NOM",
                "strategy": "pseudonymise",
                "reason": "Nom de personne — remplaçable par un pseudonyme"
            },
            {
                "text": "mohamed.ali@email.com",
                "type": "EMAIL",
                "strategy": "pseudonymise",
                "reason": "Email personnel — remplaçable"
            },
            {
                "text": "12345678",
                "type": "CIN",
                "strategy": "anonymise",
                "reason": "Numéro d'identité — hautement sensible"
            },
        ]
    })
}


class TestOllamaDetection:
    """Tests de détection avec des réponses Ollama simulées."""

    @patch("detectors.ollama_detector.requests.post")
    def test_detecte_entites_depuis_reponse_llm(self, mock_post):
        """Vérifie que les entités sont correctement extraites de la réponse JSON."""
        mock_resp = MagicMock()
        mock_resp.json.return_value = MOCK_OLLAMA_RESPONSE
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp

        text = "Je suis Mohamed Ben Ali, email: mohamed.ali@email.com, CIN: 12345678."
        result = detect(text)

        assert len(result) == 3
        types = [e["type"] for e in result]
        assert "NOM" in types
        assert "EMAIL" in types
        assert "CIN" in types

    @patch("detectors.ollama_detector.requests.post")
    def test_strategies_correctes(self, mock_post):
        """Vérifie que les stratégies anonymise/pseudonymise sont bien transmises."""
        mock_resp = MagicMock()
        mock_resp.json.return_value = MOCK_OLLAMA_RESPONSE
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp

        text = "Je suis Mohamed Ben Ali, email: mohamed.ali@email.com, CIN: 12345678."
        result = detect(text)

        cin = [e for e in result if e["type"] == "CIN"][0]
        nom = [e for e in result if e["type"] == "NOM"][0]
        assert cin["strategy"] == "anonymise"
        assert nom["strategy"] == "pseudonymise"

    @patch("detectors.ollama_detector.requests.post")
    def test_source_est_ollama(self, mock_post):
        """Vérifie que la source est marquée comme 'ollama'."""
        mock_resp = MagicMock()
        mock_resp.json.return_value = MOCK_OLLAMA_RESPONSE
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp

        text = "Je suis Mohamed Ben Ali, email: mohamed.ali@email.com, CIN: 12345678."
        result = detect(text)

        for entity in result:
            assert entity["source"] == "ollama"


class TestOllamaReponseMarkdown:
    """Tests de robustesse face aux réponses mal formatées."""

    @patch("detectors.ollama_detector.requests.post")
    def test_reponse_avec_blocs_markdown(self, mock_post):
        """Ollama envoie parfois du JSON encapsulé dans des blocs ```json."""
        json_content = json.dumps({
            "entities": [
                {"text": "Ahmed", "type": "NOM", "strategy": "pseudonymise", "reason": "nom"}
            ]
        })
        mock_resp = MagicMock()
        mock_resp.json.return_value = {
            "response": f"```json\n{json_content}\n```"
        }
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp

        result = detect("Ahmed habite Tunis.")
        assert len(result) == 1
        assert result[0]["text"] == "Ahmed"


class TestOllamaErreurs:
    """Tests de gestion des erreurs (timeout, connexion refusée, JSON invalide)."""

    @patch("detectors.ollama_detector.requests.post")
    def test_connexion_refusee(self, mock_post):
        """Si Ollama n'est pas lancé, retourne une liste vide."""
        import requests as req
        mock_post.side_effect = req.exceptions.ConnectionError("Connection refused")

        result = detect("Un texte quelconque.")
        assert result == []

    @patch("detectors.ollama_detector.requests.post")
    def test_timeout(self, mock_post):
        """Si Ollama est trop lent, retourne une liste vide."""
        import requests as req
        mock_post.side_effect = req.exceptions.Timeout("Timeout")

        result = detect("Un texte quelconque.")
        assert result == []

    @patch("detectors.ollama_detector.requests.post")
    def test_reponse_json_invalide(self, mock_post):
        """Si le LLM retourne du texte non-JSON, retourne une liste vide."""
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"response": "Je ne peux pas analyser ce texte."}
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp

        result = detect("Un texte quelconque.")
        assert result == []


class TestOllamaDisponibilite:
    """Tests de la vérification de disponibilité d'Ollama."""

    @patch("detectors.ollama_detector.requests.get")
    def test_ollama_disponible(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {
            "models": [{"name": "mistral:latest"}]
        }
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp

        assert is_available() is True

    @patch("detectors.ollama_detector.requests.get")
    def test_ollama_indisponible(self, mock_get):
        import requests as req
        mock_get.side_effect = req.exceptions.ConnectionError()

        assert is_available() is False

    @patch("detectors.ollama_detector.requests.get")
    def test_modele_non_installe(self, mock_get):
        """Ollama tourne mais le modèle mistral n'est pas installé."""
        mock_resp = MagicMock()
        mock_resp.json.return_value = {
            "models": [{"name": "llama3:latest"}]
        }
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp

        assert is_available() is False


class TestFindEntityPosition:
    """Tests de la fonction utilitaire de positionnement."""

    def test_trouve_position_simple(self):
        text = "Bonjour Mohamed comment ça va"
        start, end = _find_entity_position(text, "Mohamed", set())
        assert start == 8
        assert end == 15

    def test_evite_positions_deja_utilisees(self):
        text = "Ahmed et Ahmed sont amis"
        used = set()
        s1, e1 = _find_entity_position(text, "Ahmed", used)
        s2, e2 = _find_entity_position(text, "Ahmed", used)
        assert s1 != s2

    def test_texte_introuvable(self):
        text = "Bonjour tout le monde"
        start, end = _find_entity_position(text, "inexistant", set())
        assert start == -1
        assert end == -1
