# Paragraphe à présenter au jury — Tests

Oui, nous avons mis en place une suite de tests automatisés complète en utilisant le framework **pytest**. Notre stratégie de test se divise en deux niveaux.

Premièrement, les **tests unitaires** (40 tests), qui valident chaque composant de détection de manière isolée : le détecteur **Regex** est testé pour chaque type de donnée sensible (emails, téléphones tunisiens et internationaux, CIN, IBAN, adresses IP, dates de naissance, adresses postales et genre), le détecteur **spaCy** est testé pour la reconnaissance d'entités nommées (noms de personnes, organisations, lieux) ainsi que pour le filtrage des faux positifs (titres comme "Monsieur", "Madame"), et le détecteur **Ollama** est testé via des simulations (mocks) qui reproduisent les réponses du modèle LLM, y compris les cas d'erreur comme un timeout, une connexion refusée ou une réponse JSON mal formatée.

Deuxièmement, les **tests fonctionnels** (28 tests), qui valident le pipeline de bout en bout à travers l'API Flask : l'**import PDF** (téléversement, rejet des fichiers non-PDF, extraction des métadonnées), la **détection** (vérification que les PII sont bien identifiées après fusion et déduplication des trois détecteurs), l'**anonymisation** (vérification que les données hautement sensibles sont remplacées par des labels irréversibles comme `[CIN_REDACTED_1]`), la **pseudonymisation** (vérification de la cohérence des identifiants fictifs comme `USER001` et de la réversibilité via le endpoint `/reverse`), et enfin l'**export** (vérification que le PDF anonymisé est bien généré et téléchargeable).

L'ensemble des **72 tests passent avec succès**, ce qui nous donne une couverture fiable de toute la chaîne de traitement.
