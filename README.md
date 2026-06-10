
## 🏗️ Architecture

```
PFA/
├── backend/           # Serveur Flask + pipeline de traitement
│   ├── app.py         # Point d'entrée Flask
│   ├── config.py      # Configuration
│   ├── extractors/    # Extraction de texte depuis PDF
│   ├── detectors/     # Détection PII (regex + spaCy + Ollama)
│   ├── anonymizers/   # Anonymisation / Pseudonymisation
│   └── generators/    # Génération de PDF anonymisé
└── frontend/          # Interface web
    ├── index.html
    ├── css/style.css
    └── js/app.js
```

## 🚀 Installation

### Prérequis
- Python 3.10+
- Ollama (optionnel, pour la détection LLM)

### Étapes

```bash
# 1. Créer l'environnement virtuel
cd backend
python -m venv venv

# 2. Activer l'environnement
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Télécharger les modèles spaCy
python -m spacy download fr_core_news_md
python -m spacy download en_core_web_md

# 5. (Optionnel) Installer Ollama et un modèle
# Télécharger depuis https://ollama.com
#apres le télechargemnt, ouvrir le cmd et taper :
ollama pull mistral
```

### Lancer l'application

```bash
cd backend
python app.py
```

Ouvrir http://localhost:5000 dans le navigateur.

## 🖥️ Application bureau (Electron)

L'app desktop lance automatiquement Flask en arrière-plan.

```bash
# 1. Installer les dependances Node
npm install

# 2. Lancer l'application desktop
npm run desktop
```

Assurez-vous d'avoir deja installe les dependances Python dans [backend/](backend/) (voir section Installation).

## 🧼 Pipeline

1. **Extraction** — Texte extrait du PDF via PyMuPDF
2. **Détection** — PII identifiées par regex + spaCy + Ollama
3. **Fusion** — Résultats fusionnés et dédupliqués
4. **Anonymisation** — Le modèle LLM décide par entité :
   - **Anonymisation** : données hautement sensibles → supprimées
   - **Pseudonymisation** : données structurelles → remplacées par des fausses valeurs cohérentes
5. **Génération** — PDF anonymisé créé et téléchargeable

## 📋 Technologies

- **Flask** — Backend API
- **spaCy** — NER (reconnaissance d'entités)
- **Ollama** — LLM local (Mistral/LLaMA)
- **PyMuPDF** — Extraction PDF
- **fpdf2** — Génération PDF
- **Faker** — Génération de données fictives (pseudonymisation)
