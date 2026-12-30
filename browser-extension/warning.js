let prediction = null;

const reportButton = document.getElementById("report");
const message = document.getElementById("report-message");

reportButton.disabled = true;

async function initialize() {
    const tab = await chrome.tabs.getCurrent();

    if (!tab) return;

    const key = `tab_${tab.id}`;
    const warningKey = `warning_${tab.id}`;

    const stored = await chrome.storage.session.get([
        warningKey,
        key
    ]);

    const persistent = await chrome.storage.local.get(warningKey);

    prediction = persistent[warningKey]
        || stored[warningKey]
        || stored[key];

    if (!prediction || prediction.verdict !== "phishing") {
        document.getElementById("blocked-url").textContent =
            "Detection details unavailable";
        return;
    }

    document.getElementById("blocked-url").textContent =
        prediction.url;

    document.getElementById("risk-score").textContent =
        prediction.phishing_score == null
            ? "Blocked by domain security policy"
            : `Model risk score: ${(prediction.phishing_score * 100).toFixed(2)}%`;

    document.getElementById("decision-source").textContent =
        `Decision source: ${prediction.decision_source}`;

    const reasons = document.getElementById("warning-reasons");

    for (const reason of prediction.reasons || []) {
        const item = document.createElement("li");
        item.textContent = reason;
        reasons.appendChild(item);
    }

    reportButton.disabled = !prediction.check_id;
}

document.getElementById("safe-back").addEventListener("click", async () => {
    const tab = await chrome.tabs.getCurrent();

    if (tab) {
        await chrome.storage.local.remove(`warning_${tab.id}`);
        await chrome.storage.session.remove([`warning_${tab.id}`, `tab_${tab.id}`]);
        await chrome.tabs.update(tab.id, {
            url: "chrome://newtab/"
        });
    }
});

reportButton.addEventListener("click", async () => {
    if (!prediction?.check_id) return;

    reportButton.disabled = true;

    try {
        const response = await chrome.runtime.sendMessage({
            type: "SUBMIT_REPORT",
            report: {
                check_id: prediction.check_id,
                report_type: "false_positive",
                reason: "User disputed the phishing warning"
            }
        });

        if (!response.success) {
            throw new Error(response.error);
        }

        message.textContent =
            `Report #${response.result.id} submitted for staff review.`;
    } catch (error) {
        message.textContent = error.message;
        reportButton.disabled = false;
    }
});

initialize();


