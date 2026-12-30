const statusBox = document.getElementById("status");
const urlBox = document.getElementById("current-url");
const scoreBox = document.getElementById("score");
const reasonsBox = document.getElementById("reasons");
const scanButton = document.getElementById("scan");
const messageBox = document.getElementById("message");

let currentTab;

function render(result) {
    reasonsBox.replaceChildren();
    scoreBox.textContent = "";
    messageBox.textContent = "";

    urlBox.textContent = result?.url || currentTab?.url || "";

    if (!result || result.status === "checking") {
        statusBox.className = "status neutral";
        statusBox.textContent = result
            ? "Checking URL..."
            : "Page not checked";
        return;
    }

    if (result.status === "error") {
        statusBox.className = "status neutral";
        statusBox.textContent = "Protection unavailable";
        messageBox.textContent = result.message || "";
        return;
    }

    const phishing = result.verdict === "phishing";

    statusBox.className = phishing
        ? "status danger"
        : "status safe";

    statusBox.textContent = phishing
        ? "Phishing detected"
        : "No phishing detected";

    scoreBox.textContent = result.phishing_score == null
        ? "Decision based on domain policy"
        : `Model risk score: ${(result.phishing_score * 100).toFixed(2)}%`;

    for (const reason of result.reasons || []) {
        const item = document.createElement("li");
        item.textContent = reason;
        reasonsBox.appendChild(item);
    }
}

async function initialize() {
    [currentTab] = await chrome.tabs.query({
        active: true,
        currentWindow: true
    });

    if (!currentTab) return;

    const key = `tab_${currentTab.id}`;
    const stored = await chrome.storage.session.get(key);

    render(stored[key]);
}

scanButton.addEventListener("click", async () => {
    if (!currentTab?.url || !/^https?:\/\//.test(currentTab.url)) {
        messageBox.textContent = "This page cannot be scanned.";
        return;
    }

    scanButton.disabled = true;
    statusBox.className = "status neutral";
    statusBox.textContent = "Scanning...";

    try {
        const response = await chrome.runtime.sendMessage({
            type: "CHECK_URL",
            url: currentTab.url
        });

        if (!response.success) {
            throw new Error(response.error);
        }

        const result = {
            status: "complete",
            ...response.result
        };

        await chrome.storage.session.set({
            [`tab_${currentTab.id}`]: result
        });

        render(result);

        if (result.verdict === "phishing") {
            await chrome.tabs.update(currentTab.id, {
                url: chrome.runtime.getURL("warning.html")
            });
        }
    } catch (error) {
        render({
            status: "error",
            message: error.message
        });
    } finally {
        scanButton.disabled = false;
    }
});

initialize();
