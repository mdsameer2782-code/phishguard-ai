console.log("[PhishGuard] Content script loaded:", location.href);
let checking = false;

function showStatus(message) {
    document.getElementById(
        "phishguard-status"
    )?.remove();

    const box = document.createElement("div");

    box.id = "phishguard-status";
    box.textContent = message;
    box.setAttribute("role", "status");

    Object.assign(box.style, {
        position: "fixed",
        bottom: "20px",
        right: "20px",
        padding: "14px 20px",
        background: "#172554",
        color: "#ffffff",
        borderRadius: "8px",
        fontFamily: "Arial, sans-serif",
        fontSize: "14px",
        zIndex: "2147483647",
        maxWidth: "320px",
        boxShadow: "0 4px 16px #0003"
    });

    document.documentElement.appendChild(box);

    setTimeout(() => box.remove(), 5000);
}

document.addEventListener("click", async event => {
    const link = event.composedPath().find(
        element => element instanceof HTMLAnchorElement
    );

    if (!link || !link.href) return;

    if (event.button !== 0) return;

    let destination;

    try {
        destination = new URL(link.href);
    } catch {
        return;
    }

    if (!["http:", "https:"].includes(
        destination.protocol
    )) return;

    if (["localhost", "127.0.0.1", "[::1]"].includes(
        destination.hostname
    )) return;

    if (
        destination.origin === location.origin &&
        destination.pathname === location.pathname &&
        destination.search === location.search &&
        destination.hash
    ) return;

    event.preventDefault();
    event.stopImmediatePropagation();

    if (checking) {
        showStatus("A security check is already running.");
        return;
    }

    checking = true;

    showStatus("PhishGuard: Checking destination...");

    try {
        const response = await chrome.runtime.sendMessage({
            type: "CHECK_LINK",
            url: destination.href,
            newTab: event.ctrlKey ||
                event.metaKey ||
                event.shiftKey ||
                link.target === "_blank"
        });

        if (!response?.success) {
            throw new Error(
                response?.error || "Security check failed"
            );
        }

        showStatus("Security check completed.");

    } catch {
        showStatus(
            "PhishGuard unavailable. Link was not opened."
        );
    } finally {
        checking = false;
    }
}, true);

