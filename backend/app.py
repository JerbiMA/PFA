"""
PII Protector — Flask Application
Main entry point for the PII detection and anonymization backend.
"""
import os
import uuid
from flask import Flask, request, jsonify, send_from_directory, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename

from config import UPLOAD_FOLDER, OUTPUT_FOLDER, MAX_CONTENT_LENGTH
from extractors.pdf_extractor import extract_text_from_pdf
from detectors import regex_detector, spacy_detector, ollama_detector
from detectors.merger import merge_entities
from anonymizers.anonymizer import Anonymizer
from generators.pdf_generator import generate_pdf

# ---------------------------------------------------------------------------
# Flask app setup
# ---------------------------------------------------------------------------
app = Flask(
    __name__,
    static_folder=os.path.join(os.path.dirname(__file__), "..", "frontend"),
    static_url_path="",
)
CORS(app)
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Serve the frontend."""
    return send_from_directory(app.static_folder, "index.html")


@app.route("/upload", methods=["POST"])
def upload_and_process():
    """
    Upload a PDF or raw text, run the full PII detection + anonymization pipeline.

    Returns JSON with:
        - original_text: extracted or provided text
        - processed_text: anonymized/pseudonymized text
        - entities: list of detected PII entities with strategies
        - mapping: replacement mapping
        - stats: summary statistics
        - download_filename: name of the generated PDF
        - pdf_metadata: empty if text was provided directly
    """
    original_text = ""
    safe_name = f"{uuid.uuid4().hex[:8]}"
    upload_path = None
    pdf_metadata = {}

    # --- Check for raw text input ---
    if "text" in request.form and request.form["text"].strip():
        original_text = request.form["text"].strip()
        safe_name += "_texte"
        print("[Pipeline] Processing raw text input...")
        
    # --- Check for file upload ---
    elif "file" in request.files and request.files["file"].filename:
        file = request.files["file"]
        if not file.filename.lower().endswith(".pdf"):
            return jsonify({"error": "Seuls les fichiers PDF sont acceptés"}), 400

        safe_original = secure_filename(file.filename) or "upload.pdf"
        safe_name = f"{safe_name}_{safe_original}"
        upload_path = os.path.join(UPLOAD_FOLDER, safe_name)
        file.save(upload_path)

        try:
            print(f"[Pipeline] Extracting text from: {safe_name}")
            extraction = extract_text_from_pdf(upload_path)
            original_text = extraction["full_text"]
            pdf_metadata = extraction["metadata"]

            if not original_text.strip():
                return jsonify({
                    "error": "Le PDF ne contient pas de texte extractible "
                             "(peut-être un PDF scanné/image)"
                }), 400
        except Exception as e:
             if upload_path and os.path.exists(upload_path):
                 os.remove(upload_path)
             return jsonify({"error": f"Erreur lors de l'extraction du PDF: {str(e)}"}), 500
    else:
        return jsonify({"error": "Aucun fichier ou texte fourni"}), 400

    try:

        # --- Step 2: Detect PII ---
        print("[Pipeline] Running regex detection...")
        regex_entities = regex_detector.detect(original_text)
        print(f"[Pipeline] Regex found {len(regex_entities)} entities")

        print("[Pipeline] Running spaCy detection...")
        spacy_entities = spacy_detector.detect(original_text)
        print(f"[Pipeline] spaCy found {len(spacy_entities)} entities")

        print("[Pipeline] Running Ollama detection...")
        ollama_entities = []
        if ollama_detector.is_available():
            ollama_entities = ollama_detector.detect(original_text)
            print(f"[Pipeline] Ollama found {len(ollama_entities)} entities")
        else:
            print("[Pipeline] Ollama not available — skipping LLM detection")

        # --- Step 3: Merge & deduplicate ---
        print("[Pipeline] Merging entities...")
        merged_entities = merge_entities(
            regex_entities, spacy_entities, ollama_entities
        )
        print(f"[Pipeline] Merged into {len(merged_entities)} unique entities")

        # --- Step 4: Anonymize / Pseudonymize ---
        print("[Pipeline] Applying anonymization/pseudonymization...")
        anonymizer = Anonymizer()
        result = anonymizer.process(original_text, merged_entities)

        # --- Step 5: Generate PDF ---
        output_filename = secure_filename(f"anonymise_{safe_name}")
        if not output_filename.lower().endswith(".pdf"):
            output_filename += ".pdf"
        print(f"[Pipeline] Generating PDF: {output_filename}")
        generate_pdf(result["processed_text"], output_filename)

        # --- Return results ---
        return jsonify({
            "success": True,
            "original_text": original_text,
            "processed_text": result["processed_text"],
            "entities": [
                {
                    "text": e["text"],
                    "type": e["type"],
                    "strategy": e.get("strategy", "pseudonymise"),
                    "source": e.get("sources", [e.get("source", "unknown")]),
                    "reason": e.get("reason", ""),
                }
                for e in merged_entities
            ],
            "mapping": result["mapping"],
            "stats": result["stats"],
            "download_filename": output_filename,
            "pdf_metadata": pdf_metadata,
        })

    except Exception as e:
        print(f"[Pipeline] Error: {e}")
        return jsonify({"error": f"Erreur lors du traitement: {str(e)}"}), 500

    finally:
        # Clean up uploaded file
        if upload_path and os.path.exists(upload_path):
            os.remove(upload_path)


@app.route("/download/<filename>")
def download_file(filename):
    """Download a generated anonymized PDF."""
    file_path = os.path.join(OUTPUT_FOLDER, filename)
    if not os.path.exists(file_path):
        return jsonify({"error": "Fichier non trouvé"}), 404
    return send_file(file_path, as_attachment=True)


@app.route("/reverse", methods=["POST"])
def reverse_text():
    """
    Restore pseudonymised entities back to their original values in a given text.
    Expects JSON: { "text": "...", "mapping": [...] }
    """
    data = request.json
    if not data or "text" not in data or "mapping" not in data:
        return jsonify({"error": "Paramètres manquants (text, mapping)"}), 400

    text = data["text"]
    mapping = data["mapping"]

    restored_text = text

    # We must sort the mapping to replace longer replacements first
    # (e.g. if USER010 and USER01 exist, USER010 should be replaced first)
    # However, since they are distinct tokens, simple string replace is usually fine,
    # but sorting by length of replacement descending is safer.
    sorted_mapping = sorted(mapping, key=lambda x: len(x.get("replacement", "")), reverse=True)

    for item in sorted_mapping:
        # ONLY reverse pseudonymised data. Anonymised data is strictly irreversible.
        if item.get("strategy") == "pseudonymise":
            original = item.get("original", "")
            replacement = item.get("replacement", "")
            if original and replacement:
                restored_text = restored_text.replace(replacement, original)

    return jsonify({
        "success": True,
        "restored_text": restored_text
    })


@app.route("/status")
def status():
    """Health check endpoint — also reports Ollama availability."""
    ollama_status = ollama_detector.is_available()
    return jsonify({
        "status": "ok",
        "ollama_available": ollama_status,
        "message": (
            "Tous les composants sont opérationnels"
            if ollama_status
            else "Ollama non disponible — détection limitée (regex + spaCy uniquement)"
        ),
    })


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 60)
    print("  PII Protector — Détection & Anonymisation locale")
    print("=" * 60)
    print(f"  Upload folder : {UPLOAD_FOLDER}")
    print(f"  Output folder : {OUTPUT_FOLDER}")
    print(f"  Ollama status : ", end="")
    if ollama_detector.is_available():
        print("OK Connecte")
    else:
        print("NOT AVAILABLE (regex + spaCy uniquement)")
    print("=" * 60)

    app.run(debug=False, host="0.0.0.0", port=5000)
