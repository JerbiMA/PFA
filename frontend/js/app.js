/**
 * PII Protector — Frontend Logic
 * Handles file upload, API communication, and results display.
 */

const API_BASE = "http://localhost:5000";

// --- DOM Elements ---
const uploadSection = document.getElementById("uploadSection");
const fileInput = document.getElementById("fileInput");
const btnSelectPdf = document.getElementById("btnSelectPdf");
const filePreview = document.getElementById("filePreview");
const fileName = document.getElementById("fileName");
const fileSize = document.getElementById("fileSize");
const btnRemove = document.getElementById("btnRemove");
const processingSection = document.getElementById("processingSection");
const processingStep = document.getElementById("processingStep");
const progressFill = document.getElementById("progressFill");
const resultsSection = document.getElementById("resultsSection");
const statTotal = document.getElementById("statTotal");
const statAnonymised = document.getElementById("statAnonymised");
const statPseudonymised = document.getElementById("statPseudonymised");
const originalText = document.getElementById("originalText");
const processedText = document.getElementById("processedText");
const btnDownload = document.getElementById("btnDownload");
const btnNewFile = document.getElementById("btnNewFile");
const statusBadge = document.getElementById("statusBadge");
const btnViewEntities = document.getElementById("btnViewEntities");
const entitiesModal = document.getElementById("entitiesModal");
const entitiesBackdrop = document.getElementById("entitiesBackdrop");
const btnCloseEntities = document.getElementById("btnCloseEntities");
const entitiesGrid = document.getElementById("entitiesGrid");
const btnCopyProcessed = document.getElementById("btnCopyProcessed");

const textInput = document.getElementById("textInput");
const btnProcessText = document.getElementById("btnProcessText");

const llmInputText = document.getElementById("llmInputText");
const btnReverse = document.getElementById("btnReverse");
const restoredZone = document.getElementById("restoredZone");
const restoredText = document.getElementById("restoredText");

let selectedFile = null;
let downloadFilename = null;
let currentMapping = null;
let lastProcessedText = "";

// ============================================================
// Status Check
// ============================================================
async function checkStatus() {
    try {
        const res = await fetch(`${API_BASE}/status`);
        const data = await res.json();
        const dot = statusBadge.querySelector(".status-dot");
        const text = statusBadge.querySelector(".status-text");

        if (data.ollama_available) {
            statusBadge.className = "status-badge online";
            text.textContent = "Tous systèmes OK";
        } else {
            statusBadge.className = "status-badge partial";
            text.textContent = "Ollama non disponible";
        }
    } catch {
        statusBadge.className = "status-badge offline";
        statusBadge.querySelector(".status-text").textContent = "Backend hors ligne";
    }
}

// ============================================================
// File Upload Handling
// ============================================================
btnSelectPdf.addEventListener("click", () => fileInput.click());

fileInput.addEventListener("change", (e) => {
    if (e.target.files.length > 0) handleFileSelect(e.target.files[0]);
});

function handleFileSelect(file) {
    if (!file.name.toLowerCase().endsWith(".pdf")) {
        alert("Seuls les fichiers PDF sont acceptés.");
        return;
    }
    if (file.size > 16 * 1024 * 1024) {
        alert("Le fichier dépasse la taille maximale de 16 Mo.");
        return;
    }

    selectedFile = file;
    fileName.textContent = file.name;
    fileSize.textContent = formatSize(file.size);
    filePreview.classList.remove("hidden");
}

btnRemove.addEventListener("click", () => {
    selectedFile = null;
    fileInput.value = "";
    filePreview.classList.add("hidden");
});

function formatSize(bytes) {
    if (bytes < 1024) return bytes + " octets";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " Ko";
    return (bytes / (1024 * 1024)).toFixed(1) + " Mo";
}

// ============================================================
// Processing
// ============================================================
btnProcessText.addEventListener("click", () => {
    const text = textInput.value.trim();
    if (!selectedFile && !text) {
        alert("Ajoutez un PDF ou saisissez du texte à analyser.");
        return;
    }
    if (selectedFile) {
        processData(selectedFile, null);
        return;
    }
    processData(null, text);
});

async function processData(file, text) {
    // Show processing UI
    uploadSection.classList.add("hidden");
    processingSection.classList.remove("hidden");
    resultsSection.classList.add("hidden");

    // Simulate progress steps
    const steps = [
        { text: file ? "Extraction du texte du PDF..." : "Préparation du texte...", progress: 15 },
        { text: "Détection regex en cours...", progress: 30 },
        { text: "Analyse spaCy (NER)...", progress: 50 },
        { text: "Analyse Ollama (LLM)...", progress: 70 },
        { text: "Fusion des résultats...", progress: 85 },
        { text: "Génération du PDF anonymisé...", progress: 95 },
    ];

    let stepIndex = 0;
    const stepInterval = setInterval(() => {
        if (stepIndex < steps.length) {
            processingStep.textContent = steps[stepIndex].text;
            progressFill.style.width = steps[stepIndex].progress + "%";
            stepIndex++;
        }
    }, 2000);

    try {
        const formData = new FormData();
        if (file) formData.append("file", file);
        if (text) formData.append("text", text);

        const res = await fetch(`${API_BASE}/upload`, {
            method: "POST",
            body: formData,
        });

        clearInterval(stepInterval);
        const contentType = res.headers.get("content-type") || "";
        let data = null;

        if (contentType.includes("application/json")) {
            data = await res.json();
        } else {
            const text = await res.text();
            throw new Error(
                `Réponse non-JSON (HTTP ${res.status}). ` +
                `Début: ${text.slice(0, 120)}`
            );
        }

        if (!res.ok || data.error) {
            throw new Error(data.error || "Erreur serveur");
        }

        progressFill.style.width = "100%";
        processingStep.textContent = "Terminé !";

        setTimeout(() => displayResults(data), 500);
    } catch (err) {
        clearInterval(stepInterval);
        processingSection.classList.add("hidden");
        uploadSection.classList.remove("hidden");
        selectedFile = null;
        alert("Erreur: " + err.message);
    }
}

// ============================================================
// Display Results
// ============================================================
function displayResults(data) {
    processingSection.classList.add("hidden");
    resultsSection.classList.remove("hidden");

    // Stats
    statTotal.textContent = data.stats.total;
    statAnonymised.textContent = data.stats.anonymised;
    statPseudonymised.textContent = data.stats.pseudonymised;

    // Animate stat numbers
    animateValue(statTotal, 0, data.stats.total, 800);
    animateValue(statAnonymised, 0, data.stats.anonymised, 800);
    animateValue(statPseudonymised, 0, data.stats.pseudonymised, 800);

    // Entities modal content
    entitiesGrid.innerHTML = "";
    data.mapping.forEach((item) => {
        const card = document.createElement("div");
        const strategyClass = item.strategy === "anonymise"
            ? "badge-anonymise" : "badge-pseudonymise";
        const strategyLabel = item.strategy === "anonymise"
            ? "Anonymisé" : "Pseudonymisé";

        card.className = "entity-card";
        card.innerHTML = `
            <div class="entity-top">
                <span class="entity-label">${escapeHtml(item.type)}</span>
                <span class="badge ${strategyClass}">${strategyLabel}</span>
            </div>
            <div class="entity-main">${escapeHtml(item.original)}</div>
            <div class="entity-meta">
                <div>
                    <span class="meta-title">Remplacement</span>
                    <div>${escapeHtml(item.replacement)}</div>
                </div>
                <div>${item.reason ? escapeHtml(item.reason) : ""}</div>
            </div>
        `;
        entitiesGrid.appendChild(card);
    });

    // Text comparison
    originalText.textContent = data.original_text;
    processedText.textContent = data.processed_text;
    lastProcessedText = data.processed_text;

    // Download
    downloadFilename = data.download_filename;
    
    // Save mapping for reverse functionality
    currentMapping = data.mapping;
    
    // Reset reverse section UI
    llmInputText.value = "";
    restoredZone.classList.add("hidden");
    restoredText.textContent = "";
}

function animateValue(el, start, end, duration) {
    if (start === end) { el.textContent = end; return; }
    const range = end - start;
    const startTime = performance.now();
    function update(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        el.textContent = Math.round(start + range * eased);
        if (progress < 1) requestAnimationFrame(update);
    }
    requestAnimationFrame(update);
}

function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
}

// ============================================================
// Download & New File
// ============================================================
btnDownload.addEventListener("click", () => {
    if (!downloadFilename) return;
    window.open(`${API_BASE}/download/${downloadFilename}`, "_blank");
});

btnNewFile.addEventListener("click", () => {
    selectedFile = null;
    downloadFilename = null;
    fileInput.value = "";
    textInput.value = "";
    resultsSection.classList.add("hidden");
    uploadSection.classList.remove("hidden");
    filePreview.classList.add("hidden");
    entitiesModal.classList.add("hidden");
});

// ============================================================
// Reverse / Restore Functionality
// ============================================================
btnReverse.addEventListener("click", async () => {
    const text = llmInputText.value.trim();
    if (!text) {
        alert("Veuillez coller la réponse de l'IA à restaurer.");
        return;
    }
    if (!currentMapping || currentMapping.length === 0) {
        alert("Aucun mapping disponible. Veuillez d'abord analyser un texte.");
        return;
    }

    const oldText = btnReverse.textContent;
    btnReverse.textContent = "Restauration...";
    btnReverse.disabled = true;

    try {
        const res = await fetch(`${API_BASE}/reverse`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                text: text,
                mapping: currentMapping
            })
        });

        const data = await res.json();
        if (!res.ok || data.error) {
            throw new Error(data.error || "Erreur lors de la restauration");
        }

        restoredText.textContent = data.restored_text;
        restoredZone.classList.remove("hidden");
        
    } catch (err) {
        alert("Erreur: " + err.message);
    } finally {
        btnReverse.textContent = oldText;
        btnReverse.disabled = false;
    }
});

// ============================================================
// Entities Modal + Copy
// ============================================================
function openEntitiesModal() {
    if (!currentMapping || currentMapping.length === 0) return;
    entitiesModal.classList.remove("hidden");
}

function closeEntitiesModal() {
    entitiesModal.classList.add("hidden");
}

btnViewEntities.addEventListener("click", openEntitiesModal);
entitiesBackdrop.addEventListener("click", closeEntitiesModal);
btnCloseEntities.addEventListener("click", closeEntitiesModal);

btnCopyProcessed.addEventListener("click", async () => {
    if (!lastProcessedText) return;
    try {
        await navigator.clipboard.writeText(lastProcessedText);
        btnCopyProcessed.textContent = "Copie";
        setTimeout(() => {
            btnCopyProcessed.textContent = "Copier";
        }, 1500);
    } catch {
        alert("Impossible de copier le texte.");
    }
});

// ============================================================
// Init
// ============================================================
checkStatus();
setInterval(checkStatus, 30000);
