"""
Tests unitaires — Détecteur spaCy
Vérifie la détection NER (noms, organisations, lieux) et le filtrage des mots ignorés.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from detectors.spacy_detector import detect, SPACY_LABEL_MAP, IGNORE_WORDS


class TestSpacyDetectionNoms:
    """Tests de détection des noms de personnes."""

    def test_detecte_nom_personne(self):
        result = detect("Mohamed Ben Ali travaille chez Tunisair.")
        noms = [e for e in result if e["type"] == "NOM"]
        assert len(noms) >= 1
        assert any("Mohamed" in n["text"] for n in noms)

    def test_detecte_plusieurs_noms(self):
        text = "Ahmed Bouazizi et Fatma Jelassi ont signé le contrat."
        result = detect(text)
        noms = [e for e in result if e["type"] == "NOM"]
        assert len(noms) >= 2


class TestSpacyDetectionOrganisations:
    """Tests de détection des organisations."""

    def test_detecte_organisation(self):
        result = detect("Il a été embauché par la Banque Centrale de Tunisie.")
        orgs = [e for e in result if e["type"] == "ORGANISATION"]
        assert len(orgs) >= 1


class TestSpacyDetectionLieux:
    """Tests de détection des lieux."""

    def test_detecte_lieu(self):
        result = detect("Elle habite à Tunis depuis 2010.")
        lieux = [e for e in result if e["type"] == "LIEU"]
        assert len(lieux) >= 1
        assert any("Tunis" in l["text"] for l in lieux)


class TestSpacyMotsIgnores:
    """Tests du filtrage des mots ignorés (titres, articles, etc.)."""

    def test_ignore_monsieur(self):
        result = detect("monsieur est arrivé.")
        noms = [e for e in result if e["text"].lower() == "monsieur"]
        assert len(noms) == 0

    def test_ignore_madame(self):
        result = detect("madame a confirmé le rendez-vous.")
        noms = [e for e in result if e["text"].lower() == "madame"]
        assert len(noms) == 0


class TestSpacyStructure:
    """Tests de la structure des résultats retournés."""

    def test_source_est_spacy(self):
        result = detect("Mohamed travaille à Tunis.")
        for entity in result:
            assert entity["source"] == "spacy"

    def test_champs_obligatoires(self):
        result = detect("Ahmed vit à Sousse.")
        for entity in result:
            assert "text" in entity
            assert "type" in entity
            assert "start" in entity
            assert "end" in entity
            assert "source" in entity
            assert "strategy" in entity

    def test_strategy_est_none(self):
        """La stratégie doit être None car elle sera décidée plus tard par Ollama."""
        result = detect("Mohamed Ben Ali habite Tunis.")
        for entity in result:
            assert entity["strategy"] is None

    def test_types_mappes_correctement(self):
        """Vérifie que seuls les types définis dans SPACY_LABEL_MAP sont retournés."""
        result = detect("Ahmed travaille pour Tunisair à Sfax.")
        valid_types = set(SPACY_LABEL_MAP.values())
        for entity in result:
            assert entity["type"] in valid_types

    def test_texte_vide(self):
        result = detect("")
        assert result == []
