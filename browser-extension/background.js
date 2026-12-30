function privateWarning(result) {
    const parsed = new URL(result.url);

    return {
        ...result,
        url: parsed.origin,
        status: "complete"
    };
}

chrome.storage.local.setAccessLevel({
    accessLevel: "TRUSTED_CONTEXTS"
}).catch(console.error);

const approvedNavigations = new Map();

async function handleLinkCheck(message, sender) {
    const sourceTabId = sender.tab?.id;

    if (sourceTabId == null) {
        throw new Error("Invalid source tab");
    }

    if (!supportedUrl(message.url)) {
        throw new Error("Unsupported destination");
    }

    const result = await checkUrl(message.url);

    if (!["benign", "phishing"].includes(result.verdict)) {
        throw new Error("Invalid prediction verdict");
    }

    let tabId = sourceTabId;

    if (message.newTab) {
        const tab = await chrome.tabs.create({
            url: "about:blank",
            active: true
        });

        tabId = tab.id;
    }

    await chrome.storage.session.set({
        [`tab_${tabId}`]: {
            status: "complete",
            ...result
        }
    });

    await updateBadge(tabId, result.verdict);

    if (result.verdict === "phishing") {
        await chrome.storage.local.set({
            [`warning_${tabId}`]: privateWarning(result)
        });
        await chrome.tabs.update(tabId, {
            url: chrome.runtime.getURL("warning.html")
        });
    } else {
        approvedNavigations.set(tabId, {
            url: new URL(message.url).href,
            expires: Date.now() + 10000
        });

        await chrome.tabs.update(tabId, {
            url: message.url
        });
    }

    return result;
}

async function getApiUrl() {
    const stored = await chrome.storage.local.get("apiUrl");
    return stored.apiUrl || "http://127.0.0.1:8000";
}
const activeChecks = new Map();

function supportedUrl(url) {
    try {
        const parsed = new URL(url);

        return ["http:", "https:"].includes(parsed.protocol)
            && !["localhost", "127.0.0.1", "[::1]"].includes(
                parsed.hostname
            );
    } catch {
        return false;
    }
}

async function getApiHeaders() {
    const stored = await chrome.storage.local.get("apiKey");

    if (!stored.apiKey) {
        throw new Error(
            "API key not configured. Open extension settings."
        );
    }

    return {
        "Content-Type": "application/json",
        "X-API-Key": stored.apiKey
    };
}

async function submitReport(report) {
    const response = await fetch(`${await getApiUrl()}/api/v1/reports`, {
        method: "POST",
        headers: await getApiHeaders(),
        body: JSON.stringify(report),
        signal: AbortSignal.timeout(10000)
    });

    if (!response.ok) {
        throw new Error(
            `Report submission failed: ${response.status}`
        );
    }

    return response.json();
}

async function checkUrl(url) {
    const response = await fetch(`${await getApiUrl()}/api/v1/predict`, {
        method: "POST",
        headers: await getApiHeaders(),
        body: JSON.stringify({ url }),
        signal: AbortSignal.timeout(15000)
    });

    if (!response.ok) {
        throw new Error(`Prediction failed: ${response.status}`);
    }

    return response.json();
}

async function updateBadge(tabId, verdict) {
    const badges = {
        benign: { text: "OK", color: "#15803d" },
        phishing: { text: "!", color: "#dc2626" },
        error: { text: "?", color: "#64748b" },
        checking: { text: "...", color: "#2563eb" }
    };

    const badge = badges[verdict] || badges.error;

    await chrome.action.setBadgeText({
        tabId,
        text: badge.text
    });

    await chrome.action.setBadgeBackgroundColor({
        tabId,
        color: badge.color
    });
}

chrome.webNavigation.onBeforeNavigate.addListener(async (details) => {
    if (details.frameId !== 0) return;

    const { tabId, url } = details;
    const token = crypto.randomUUID();

    const approved = approvedNavigations.get(tabId);

    if (approved) {
        approvedNavigations.delete(tabId);

        if (
            approved.url === url &&
            approved.expires > Date.now()
        ) {
            activeChecks.set(tabId, token);
            return;
        }
    }

    activeChecks.set(tabId, token);

    if (!supportedUrl(url)) {
        if (
            url === "about:blank" ||
            url === "chrome://newtab/" ||
            url.startsWith(chrome.runtime.getURL("warning.html"))
        ) {
            return;
        }

        await chrome.storage.session.remove(`tab_${tabId}`);
        await chrome.action.setBadgeText({
            tabId,
            text: ""
        });

        return;
    }

    try {
        await updateBadge(tabId, "checking");

        await chrome.storage.session.set({
            [`tab_${tabId}`]: {
                status: "checking",
                url
            }
        });

        const result = await checkUrl(url);

        if (activeChecks.get(tabId) !== token) return;

        await chrome.storage.session.set({
            [`tab_${tabId}`]: {
                status: "complete",
                ...result
            }
        });

        await updateBadge(tabId, result.verdict);

        if (result.verdict === "phishing") {
        await chrome.storage.local.set({
            [`warning_${tabId}`]: privateWarning(result)
        });
            await chrome.tabs.update(tabId, {
                url: chrome.runtime.getURL("warning.html")
            });
        }
    } catch (error) {
        if (activeChecks.get(tabId) !== token) return;

        await chrome.storage.session.set({
            [`tab_${tabId}`]: {
                status: "error",
                url,
                message: "Detection service unavailable"
            }
        });

        await updateBadge(tabId, "error").catch(() => {});
    }
});

chrome.tabs.onRemoved.addListener((tabId) => {
    approvedNavigations.delete(tabId);
    activeChecks.delete(tabId);
    chrome.storage.local.remove(`warning_${tabId}`);
    chrome.storage.session.remove(`tab_${tabId}`);
});

chrome.runtime.onMessage.addListener((message, sender, respond) => {
    if (message.type === "CHECK_LINK") {
        handleLinkCheck(message, sender)
            .then(result => respond({
                success: true,
                result
            }))
            .catch(error => respond({
                success: false,
                error: error.message
            }));

        return true;
    }

    if (message.type === "CHECK_URL") {
        checkUrl(message.url)
            .then(result => respond({ success: true, result }))
            .catch(error => respond({
                success: false,
                error: error.message
            }));

        return true;
    }

    if (message.type === "SUBMIT_REPORT") {
        submitReport(message.report)
        .then(result => respond({ success: true, result }))
        .catch(error => respond({
            success: false,
            error: error.message
        }));

        return true;
    }
});





