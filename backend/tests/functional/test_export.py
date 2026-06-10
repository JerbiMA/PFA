"""
Test fonctionnel — Export
Vérifie que le PDF anonymisé est correctement généré et téléchargeable.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from unittest.mock import patch
from generators.pdf_generator import generate_pdf
from config import OUTPUT_FOLDER


class TestExportPDFGeneration:
    """Tests directs du module de génération PDF."""

    def test_genere_fichier_pdf(self):
        """Vérifie qu'un fichier PDF est créé sur le disque."""
        output_name = "test_export_output.pdf"
        output_path = os.path.join(OUTPUT_FOLDER, output_name)

        try:
            generate_pdf("Ceci est un texte anonymisé de test.", output_name)
            assert os.path.exists(output_path)
            assert os.path.getsize(output_path) > 0
        finally:
            if os.path.exists(output_path):
                os.remove(output_path)

    def test_genere_pdf_avec_caracteres_speciaux(self):
        """Vérifie que les caractères accentués sont gérés correctement."""
        output_name = "test_export_accents.pdf"
        output_path = os.path.join(OUTPUT_FOLDER, output_name)

        try:
            text = "Données de l'employé : [NOM_REDACTED_1], né à Béja, région de Kébili."
            generate_pdf(text, output_name)
            assert os.path.exists(output_path)
            assert os.path.getsize(output_path) > 0
        finally:
            if os.path.exists(output_path):
                os.remove(output_path)

    def test_genere_pdf_multilignes(self):
        """Vérifie que le texte multiligne est correctement formaté en PDF."""
        output_name = "test_export_multiline.pdf"
        output_path = os.path.join(OUTPUT_FOLDER, output_name)

        try:
            text = "Ligne 1: USER001 habite LIEU001.\nLigne 2: Son email est EMAIL001.\nLigne 3: Fin du document."
            generate_pdf(text, output_name)
            assert os.path.exists(output_path)
            assert os.path.getsize(output_path) > 100  # Plus qu'un PDF vide
        finally:
            if os.path.exists(output_path):
                os.remove(output_path)


class TestExportViaAPI:
    """Tests de l'export et du téléchargement via l'API Flask."""

    @patch("app.ollama_detector")
    def test_upload_retourne_nom_fichier_pdf(self, mock_ollama, client):
        """Vérifie que l'API retourne un nom de fichier PDF dans la réponse."""
        mock_ollama.is_available.return_value = False

        response = client.post("/upload", data={
            "text": "Mohamed Ben Ali, email: test@test.com."
        })

        assert response.status_code == 200
        json_data = response.get_json()
        assert "download_filename" in json_data
        assert json_data["download_filename"].endswith(".pdf")

    @patch("app.ollama_detector")
    def test_download_fichier_genere(self, mock_ollama, client):
        """Vérifie que le fichier généré est téléchargeable via /download/."""
        mock_ollama.is_available.return_value = False

        # 1. Traiter un texte pour générer le PDF
        response = client.post("/upload", data={
            "text": "Ahmed Bouazizi, CIN: 12345678."
        })
        assert response.status_code == 200
        filename = response.get_json()["download_filename"]

        # 2. Télécharger le fichier
        download_response = client.get(f"/download/{filename}")
        assert download_response.status_code == 200

        # 3. Nettoyer
        file_path = os.path.join(OUTPUT_FOLDER, filename)
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except PermissionError:
            pass  # Windows peut verrouiller le fichier temporairement

    def test_download_fichier_inexistant(self, client):
        """Vérifie qu'un fichier inexistant retourne une erreur 404."""
        response = client.get("/download/fichier_inexistant.pdf")
        assert response.status_code == 404

    @patch("app.ollama_detector")
    def test_status_endpoint(self, mock_ollama, client):
        """Vérifie le endpoint /status (health check)."""
        mock_ollama.is_available.return_value = False

        response = client.get("/status")
        assert response.status_code == 200
        json_data = response.get_json()
        assert json_data["status"] == "ok"
        assert "ollama_available" in json_data
