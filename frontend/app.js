const API = {
    health: "/health",
    detections: "/detections/"
};

let currentMode = "email";

const elements = {
    emailMode: document.getElementById("emailMode"),
    urlMode: document.getElementById("urlMode"),

    emailFields: document.getElementById("emailFields"),
    urlFields: document.getElementById("urlFields"),

    emailSubject: document.getElementById("emailSubject"),
    emailContent: document.getElementById("emailContent"),
    urlContent: document.getElementById("urlContent"),

    scanForm: document.getElementById("scanForm"),
    analyzeButton: document.getElementById("analyzeButton"),
    refreshButton: document.getElementById("refreshButton"),
    formError: document.getElementById("formError"),

    apiStatus: document.getElementById("apiStatus"),
    apiStatusText: document.getElementById("apiStatusText"),
    sidebarApiStatus: document.getElementById("sidebarApiStatus"),
    engineStatus: document.getElementById("engineStatus"),

    totalScans: document.getElementById("totalScans"),
    phishingScans: document.getElementById("phishingScans"),
    benignScans: document.getElementById("benignScans"),

    emptyResult: document.getElementById("emptyResult"),
    resultContent: document.getElementById("resultContent"),
    resultTitle: document.getElementById("resultTitle"),
    resultBadge: document.getElementById("resultBadge"),
    resultScore: document.getElementById("resultScore"),
    scoreFill: document.getElementById("scoreFill"),
    resultId: document.getElementById("resultId"),
    resultVersion: document.getElementById("resultVersion"),
    resultType: document.getElementById("resultType"),
    resultTime: document.getElementById("resultTime"),

    historyList: document.getElementById("historyList"),
    historyCount: document.getElementById("historyCount")
};


/* --------------------------------------------------
   API STATUS
-------------------------------------------------- */

function updateApiStatus(online) {
    const dot = elements.apiStatus.querySelector(".status-dot");
    const sidebarDot = document.querySelector(
        ".engine-heading .status-dot"
    );

    if (online) {
        dot.className = "status-dot online";
        sidebarDot.className = "status-dot online";

        elements.apiStatusText.textContent = "API online";
        elements.sidebarApiStatus.textContent = "Connection available";
        elements.sidebarApiStatus.style.color = "var(--green)";
        elements.engineStatus.textContent = "Online";
        elements.engineStatus.style.color = "var(--green)";
    } else {
        dot.className = "status-dot offline";
        sidebarDot.className = "status-dot offline";

        elements.apiStatusText.textContent = "API unavailable";
        elements.sidebarApiStatus.textContent = "Connection unavailable";
        elements.sidebarApiStatus.style.color = "var(--red)";
        elements.engineStatus.textContent = "Offline";
        elements.engineStatus.style.color = "var(--red)";
    }
}

async function checkHealth() {
    try {
        const response = await fetch(API.health);

        if (!response.ok) {
            throw new Error("API health check failed.");
        }

        const data = await response.json();
        updateApiStatus(data.status === "healthy");

    } catch (error) {
        updateApiStatus(false);
    }
}


/* --------------------------------------------------
   INPUT MODE
-------------------------------------------------- */

function switchMode(mode) {
    currentMode = mode;

    elements.emailMode.classList.toggle(
        "active",
        mode === "email"
    );

    elements.urlMode.classList.toggle(
        "active",
        mode === "url"
    );

    elements.emailFields.hidden = mode !== "email";
    elements.urlFields.hidden = mode !== "url";

    hideError();
}

elements.emailMode.addEventListener("click", () => {
    switchMode("email");
});

elements.urlMode.addEventListener("click", () => {
    switchMode("url");
});


/* --------------------------------------------------
   ERROR HANDLING
-------------------------------------------------- */

function showError(message) {
    elements.formError.textContent = message;
    elements.formError.hidden = false;
}

function hideError() {
    elements.formError.textContent = "";
    elements.formError.hidden = true;
}

function getErrorMessage(data) {
    const detail = data?.detail;

    if (typeof detail === "string") {
        return detail;
    }

    if (Array.isArray(detail)) {
        return detail
            .map(item => item.msg || "Invalid input")
            .join(", ");
    }

    return "The request could not be completed.";
}


/* --------------------------------------------------
   RESULT DISPLAY
-------------------------------------------------- */

function formatDate(value) {
    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return "Unknown";
    }

    return date.toLocaleString();
}

function displayResult(data) {
    const isPhishing = data.prediction === "phishing";

    const percentage = (
        Number(data.risk_score) * 100
    );

    elements.emptyResult.hidden = true;
    elements.resultContent.hidden = false;

    elements.resultTitle.textContent = isPhishing
        ? "Potential phishing detected"
        : "Classified as benign";

    elements.resultBadge.textContent = isPhishing
        ? "PHISHING"
        : "BENIGN";

    elements.resultBadge.className = isPhishing
        ? "result-badge phishing"
        : "result-badge benign";

    elements.resultScore.textContent =
        `${percentage.toFixed(2)}%`;

    elements.scoreFill.style.width =
        `${Math.min(100, Math.max(0, percentage))}%`;

    elements.scoreFill.classList.toggle(
        "benign-fill",
        !isPhishing
    );

    elements.resultId.textContent = `#${data.id}`;
    elements.resultVersion.textContent = data.model_version;
    elements.resultType.textContent = data.input_type.toUpperCase();
    elements.resultTime.textContent = formatDate(data.created_at);
}


/* --------------------------------------------------
   SCANNING
-------------------------------------------------- */

elements.scanForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    hideError();

    let payload;

    if (currentMode === "email") {
        const content = elements.emailContent.value.trim();

        if (!content) {
            showError("Please enter the email body.");
            return;
        }

        payload = {
            input_type: "email",
            subject: elements.emailSubject.value.trim() || null,
            content
        };
    } else {
        const content = elements.urlContent.value.trim();

        if (!content) {
            showError("Please enter a URL.");
            return;
        }

        payload = {
            input_type: "url",
            content
        };
    }

    elements.analyzeButton.disabled = true;
    elements.analyzeButton.textContent = "Analyzing...";

    try {
        const response = await fetch(API.detections, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(payload)
        });

        const data = await response.json().catch(() => ({}));

        if (!response.ok) {
            throw new Error(getErrorMessage(data));
        }

        displayResult(data);

        // Refresh statistics and history after a successful scan.
        await loadHistory();

    } catch (error) {
        showError(
            error.message || "Unable to connect to the detection API."
        );

    } finally {
        elements.analyzeButton.disabled = false;
        elements.analyzeButton.innerHTML =
            "<span>⌕</span> Analyze threat <span>→</span>";
    }
});


/* --------------------------------------------------
   HISTORY DISPLAY
-------------------------------------------------- */

function getDetectionName(record) {
    const content = String(record.content || "");

    if (record.input_type === "url") {
        return content;
    }

    const subjectMatch = content.match(/^Subject:\s*(.*)$/im);

    if (subjectMatch && subjectMatch[1].trim()) {
        return subjectMatch[1].trim();
    }

    return content.replace(/\s+/g, " ").slice(0, 90) || "Untitled email";
}

function createHistoryElement(record) {
    const row = document.createElement("div");
    row.className = "history-row";

    const nameCell = document.createElement("div");

    const name = document.createElement("div");
    name.className = "detection-name";
    name.textContent = getDetectionName(record);

    const id = document.createElement("span");
    id.className = "detection-id";
    id.textContent = `ID #${record.id}`;

    nameCell.append(name, id);

    const type = document.createElement("span");
    type.className = "type-chip";
    type.textContent = record.input_type;

    const classification = document.createElement("span");
    classification.className =
        `classification-chip ${record.prediction}`;

    classification.textContent = record.prediction;

    const score = document.createElement("span");
    score.className = "model-score";
    score.textContent =
        `${(Number(record.risk_score) * 100).toFixed(1)}%`;

    const date = document.createElement("span");
    date.className = "history-date";
    date.textContent = formatDate(record.created_at);

    row.append(nameCell, type, classification, score, date);

    return row;
}

function displayHistory(records) {
    elements.historyList.replaceChildren();

    if (!records.length) {
        const empty = document.createElement("div");
        empty.className = "history-empty";
        empty.textContent = "No detection records found.";
        elements.historyList.appendChild(empty);

        elements.historyCount.textContent = "0 records";
        return;
    }

    let phishingCount = 0;
    let benignCount = 0;

    records.forEach(record => {
        if (record.prediction === "phishing") {
            phishingCount++;
        } else if (record.prediction === "benign") {
            benignCount++;
        }

        elements.historyList.appendChild(
            createHistoryElement(record)
        );
    });

    // Use the complete history returned by PostgreSQL.
    elements.totalScans.textContent = records.length;
    elements.phishingScans.textContent = phishingCount;
    elements.benignScans.textContent = benignCount;

    elements.historyCount.textContent =
        `${records.length} total records`;

    // Avoid presenting these counts as a live threat rate.
}


/* --------------------------------------------------
   LOAD HISTORY
-------------------------------------------------- */

async function loadHistory() {
    try {
        const response = await fetch(API.detections);

        if (!response.ok) {
            throw new Error("Unable to retrieve detection history.");
        }

        const records = await response.json();

        if (!Array.isArray(records)) {
            throw new Error("Unexpected detection history response.");
        }

        displayHistory(records);

        return records;

    } catch (error) {
        elements.historyList.replaceChildren();

        const errorMessage = document.createElement("div");
        errorMessage.className = "history-empty";
        errorMessage.textContent = error.message;

        elements.historyList.appendChild(errorMessage);

        elements.historyCount.textContent = "History unavailable";

        elements.totalScans.textContent = "—";
        elements.phishingScans.textContent = "—";
        elements.benignScans.textContent = "—";

        return null;
    }
}


/* --------------------------------------------------
   REFRESH
-------------------------------------------------- */

async function refreshDashboard() {
    elements.refreshButton.disabled = true;
    elements.refreshButton.textContent = "Refreshing...";

    await Promise.all([
        checkHealth(),
        loadHistory()
    ]);

    elements.refreshButton.disabled = false;
    elements.refreshButton.textContent = "↻  Refresh data";
}

elements.refreshButton.addEventListener(
    "click",
    refreshDashboard
);


/* --------------------------------------------------
   NAVIGATION
-------------------------------------------------- */

document.querySelectorAll(".nav-link").forEach(link => {
    link.addEventListener("click", () => {
        document.querySelectorAll(".nav-link").forEach(item => {
            item.classList.remove("active");
        });

        link.classList.add("active");
    });
});


/* --------------------------------------------------
   INITIALIZATION
-------------------------------------------------- */

async function initializeDashboard() {
    await Promise.all([
        checkHealth(),
        loadHistory()
    ]);
}

initializeDashboard();
