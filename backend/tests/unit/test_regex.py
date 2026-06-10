"""
Tests unitaires — Détecteur Regex
Vérifie que chaque pattern regex détecte correctement les PII structurées.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from detectors.regex_detector import detect


class TestRegexEmail:
    """Tests de détection des adresses email."""

    def test_email_simple(self):
        result = detect("Contactez-moi à test@example.com pour plus d'infos.")
        emails = [e for e in result if e["type"] == "EMAIL"]
        assert len(emails) == 1
        assert emails[0]["text"] == "test@example.com"

    def test_email_avec_tirets(self):
        result = detect("Email: jean-pierre.dupont@entreprise.tn")
        emails = [e for e in result if e["type"] == "EMAIL"]
        assert len(emails) == 1
        assert "jean-pierre.dupont" in emails[0]["text"]

    def test_pas_de_faux_email(self):
        result = detect("Ce n'est pas un email : bonjour tout le monde.")
        emails = [e for e in result if e["type"] == "EMAIL"]
        assert len(emails) == 0


class TestRegexTelephone:
    """Tests de détection des numéros de téléphone."""

    def test_telephone_tunisien_local(self):
        result = detect("Appelez le 55123456 pour confirmer.")
        tels = [e for e in result if e["type"] == "TELEPHONE"]
        assert len(tels) >= 1
        assert any("55123456" in t["text"] for t in tels)

    def test_telephone_tunisien_international(self):
        result = detect("Mon numéro est +216 55 123 456.")
        tels = [e for e in result if e["type"] == "TELEPHONE"]
        assert len(tels) >= 1
        assert any("+216" in t["text"] for t in tels)

    def test_pas_de_faux_telephone(self):
        result = detect("Il y a 100 personnes dans la salle.")
        tels = [e for e in result if e["type"] == "TELEPHONE"]
        assert len(tels) == 0


class TestRegexCIN:
    """Tests de détection du numéro CIN tunisien."""

    def test_cin_8_chiffres(self):
        result = detect("Mon CIN est 12345678.")
        cins = [e for e in result if e["type"] == "CIN"]
        assert len(cins) >= 1
        assert any("12345678" in c["text"] for c in cins)


class TestRegexIBAN:
    """Tests de détection des numéros IBAN."""

    def test_iban_tunisien(self):
        result = detect("IBAN: TN59 1000 2000 3000 4000 5000")
        ibans = [e for e in result if e["type"] == "IBAN"]
        assert len(ibans) == 1
        assert "TN59" in ibans[0]["text"]


class TestRegexDateNaissance:
    """Tests de détection des dates de naissance."""

    def test_date_format_slash(self):
        result = detect("Né le 15/03/1990 à Tunis.")
        dates = [e for e in result if e["type"] == "DATE_NAISSANCE"]
        assert len(dates) >= 1
        assert any("15/03/1990" in d["text"] for d in dates)

    def test_date_format_texte(self):
        result = detect("Né le 12 mars 1990 à Sousse.")
        dates = [e for e in result if e["type"] == "DATE_NAISSANCE"]
        assert len(dates) >= 1
        assert any("12 mars 1990" in d["text"] for d in dates)


class TestRegexIP:
    """Tests de détection des adresses IP."""

    def test_ip_v4(self):
        result = detect("Connexion depuis 192.168.1.100 détectée.")
        ips = [e for e in result if e["type"] == "IP"]
        assert len(ips) == 1
        assert ips[0]["text"] == "192.168.1.100"

    def test_pas_de_fausse_ip(self):
        result = detect("Le numéro 999.999.999.999 n'est pas une IP valide.")
        ips = [e for e in result if e["type"] == "IP"]
        assert len(ips) == 0


class TestRegexAdresse:
    """Tests de détection des adresses postales."""

    def test_adresse_rue(self):
        result = detect("J'habite au 12 rue de la Liberté à Tunis.")
        adresses = [e for e in result if e["type"] == "ADRESSE"]
        assert len(adresses) >= 1
        assert any("rue de la Liberté" in a["text"] for a in adresses)

    def test_adresse_avenue(self):
        result = detect("Bureau situé avenue Habib Bourguiba.")
        adresses = [e for e in result if e["type"] == "ADRESSE"]
        assert len(adresses) >= 1


class TestRegexGenre:
    """Tests de détection du genre."""

    def test_genre_monsieur(self):
        result = detect("Monsieur Ahmed est arrivé.")
        genres = [e for e in result if e["type"] == "GENRE"]
        assert len(genres) >= 1

    def test_genre_madame(self):
        result = detect("Madame Fatma a confirmé.")
        genres = [e for e in result if e["type"] == "GENRE"]
        assert len(genres) >= 1


class TestRegexSourceEtStructure:
    """Tests de la structure des résultats."""

    def test_source_est_regex(self):
        result = detect("Email: test@test.com")
        for entity in result:
            assert entity["source"] == "regex"

    def test_champs_obligatoires_presents(self):
        result = detect("Contactez test@test.com")
        for entity in result:
            assert "text" in entity
            assert "type" in entity
            assert "start" in entity
            assert "end" in entity
            assert "source" in entity

    def test_texte_vide(self):
        result = detect("")
        assert result == []
