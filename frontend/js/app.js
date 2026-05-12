/**
 * PII Protector — Frontend Logic
 * Handles file upload, API communication, and results display.
 */

const API_BASE = "http://localhost:5000";

// --- DOM Elements ---
const uploadSection = document.getElementById("uploadSection");
const uploadZone = document.getElementById("uploadZone");
const fileInput = document.getElementById("fileInput");
const filePreview = document.getElementById("filePreview");
const fileName = document.getElementById("fileName");
const fileSize = document.getElementById("fileSize");
const btnRemove = document.getElementById("btnRemove");
const btnProcess = document.getElementById("btnProcess");
const processingSection = document.getElementById("processingSection");
const processingStep = document.getElementById("processingStep");
const progressFill = document.getElementById("progressFill");
const resultsSection = document.getElementById("resultsSection");
const statTotal = document.getElementById("statTotal");
const statAnonymised = document.getElementById("statAnonymised");
const statPseudonymised = document.getElementById("statPseudonymised");
const entitiesBody = document.getElementById("entitiesBody");
const originalText = document.getElementById("originalText");
const processedText = document.getElementById("processedText");
const btnDownload = document.getElementById("btnDownload");
const btnNewFile = document.getElementById("btnNewFile");
const statusBadge = document.getElementById("statusBadge");

const tabPdf = document.getElementById("tabPdf");
const tabText = document.getElementById("tabText");
const textZone = document.getElementById("textZone");
const textInput = document.getElementById("textInput");
const btnProcessText = document.getElementById("btnProcessText");

const llmInputText = document.getElementById("llmInputText");
const btnReverse = document.getElementById("btnReverse");
const restoredZone = document.getElementById("restoredZone");
const restoredText = document.getElementById("restoredText");

let selectedFile = null;
let downloadFilename = null;
let currentMapping = null;

// ============================================================
// Tabs Handling
// ============================================================
tabPdf.addEventListener("click", () => {
    tabPdf.classList.add("active");
    tabText.classList.remove("active");
    uploadZone.classList.remove("hidden");
    textZone.classList.add("hidden");
    if (selectedFile) {
        uploadZone.classList.add("hidden");
        filePreview.classList.remove("hidden");
    }
});

tabText.addEventListener("click", () => {
    tabText.classList.add("active");
    tabPdf.classList.remove("active");
    uploadZone.classList.add("hidden");
    filePreview.classList.add("hidden");
    textZone.classList.remove("hidden");
});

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
uploadZone.addEventListener("click", () => fileInput.click());

uploadZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    uploadZone.classList.add("drag-over");
});

uploadZone.addEventListener("dragleave", () => {
    uploadZone.classList.remove("drag-over");
});

uploadZone.addEventListener("drop", (e) => {
    e.preventDefault();
    uploadZone.classList.remove("drag-over");
    const files = e.dataTransfer.files;
    if (files.length > 0) handleFileSelect(files[0]);
});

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
    uploadZone.classList.add("hidden");
    filePreview.classList.remove("hidden");
}

btnRemove.addEventListener("click", () => {
    selectedFile = null;
    fileInput.value = "";
    filePreview.classList.add("hidden");
    uploadZone.classList.remove("hidden");
});

function formatSize(bytes) {
    if (bytes < 1024) return bytes + " octets";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " Ko";
    return (bytes / (1024 * 1024)).toFixed(1) + " Mo";
}

// ============================================================
// Processing
// ============================================================
btnProcess.addEventListener("click", () => {
    if (!selectedFile) return;
    processData(selectedFile, null);
});

btnProcessText.addEventListener("click", () => {
    const text = textInput.value.trim();
    if (!text) {
        alert("Veuillez entrer du texte à analyser.");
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
        const data = await res.json();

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
        filePreview.classList.add("hidden");
        uploadZone.classList.remove("hidden");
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

    // Entities table
    entitiesBody.innerHTML = "";
    data.mapping.forEach((item) => {
        const tr = document.createElement("tr");
        const strategyClass = item.strategy === "anonymise"
            ? "badge-anonymise" : "badge-pseudonymise";
        const strategyLabel = item.strategy === "anonymise"
            ? "Anonymisé" : "Pseudonymisé";

        tr.innerHTML = `
            <td><code>${escapeHtml(item.original)}</code></td>
            <td><span class="badge badge-type">${escapeHtml(item.type)}</span></td>
            <td><span class="badge ${strategyClass}">${strategyLabel}</span></td>
            <td><code>${escapeHtml(item.replacement)}</code></td>
            <td>${item.reason ? escapeHtml(item.reason) : "—"}</td>
        `;
        entitiesBody.appendChild(tr);
    });

    // Text comparison
    originalText.textContent = data.original_text;
    processedText.textContent = data.processed_text;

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
    
    // Reset to PDF tab or current active tab
    if (tabPdf.classList.contains("active")) {
        filePreview.classList.add("hidden");
        uploadZone.classList.remove("hidden");
    } else {
        textZone.classList.remove("hidden");
    }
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
// Init
// ============================================================
checkStatus();
setInterval(checkStatus, 30000);
