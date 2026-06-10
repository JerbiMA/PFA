"""
Test fonctionnel — Import PDF
Vérifie que l'application accepte un fichier PDF et en extrait le texte correctement.
"""
import sys
import os
import io
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from unittest.mock import patch, MagicMock


class TestImportPDF:
    """Tests d'import et d'extraction de fichiers PDF via l'API."""

    @patch("app.extract_text_from_pdf")
    @patch("app.ollama_detector")
    def test_upload_pdf_retourne_texte_extrait(self, mock_ollama, mock_extract, client):
        """Vérifie qu'un PDF uploadé est traité et que le texte extrait est renvoyé."""
        mock_ollama.is_available.return_value = False
        mock_extract.return_value = {
            "full_text": "Mohamed Ben Ali, né le 15/03/1990.",
            "metadata": {"title": "Test", "author": "", "page_count": 1}
        }

        data = {
            "file": (io.BytesIO(b"%PDF-1.4 fake content"), "document.pdf")
        }
        response = client.post("/upload", data=data, content_type="multipart/form-data")

        assert response.status_code == 200
        json_data = response.get_json()
        assert json_data["success"] is True
        assert "Mohamed Ben Ali" in json_data["original_text"]

    def test_upload_fichier_non_pdf_refuse(self, client):
        """Vérifie que l'envoi d'un fichier non-PDF est refusé avec une erreur 400."""
        data = {
            "file": (io.BytesIO(b"contenu texte"), "document.txt")
        }
        response = client.post("/upload", data=data, content_type="multipart/form-data")

        assert response.status_code == 400
        json_data = response.get_json()
        assert "PDF" in json_data["error"]

    def test_upload_sans_fichier_ni_texte(self, client):
        """Vérifie qu'une requête vide retourne une erreur 400."""
        response = client.post("/upload", data={}, content_type="multipart/form-data")

        assert response.status_code == 400
        json_data = response.get_json()
        assert "error" in json_data

    @patch("app.extract_text_from_pdf")
    @patch("app.ollama_detector")
    def test_upload_pdf_retourne_metadata(self, mock_ollama, mock_extract, client):
        """Vérifie que les métadonnées du PDF sont incluses dans la réponse."""
        mock_ollama.is_available.return_value = False
        mock_extract.return_value = {
            "full_text": "Contenu du document de test.",
            "metadata": {"title": "Mon Document", "author": "Ahmed", "page_count": 3}
        }

        data = {
            "file": (io.BytesIO(b"%PDF-1.4 fake content"), "rapport.pdf")
        }
        response = client.post("/upload", data=data, content_type="multipart/form-data")

        assert response.status_code == 200
        json_data = response.get_json()
        assert json_data["pdf_metadata"]["title"] == "Mon Document"
        assert json_data["pdf_metadata"]["page_count"] == 3
