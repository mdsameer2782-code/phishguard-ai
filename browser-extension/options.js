const keyInput = document.getElementById("api-key");
const urlInput = document.getElementById("api-url");
const message = document.getElementById("message");

async function initialize() {
    const stored = await chrome.storage.local.get([
        "apiKey", "apiUrl"
    ]);

    urlInput.value =
        stored.apiUrl || "http://127.0.0.1:8000";

    if (stored.apiKey) {
        message.textContent = "An API key is configured.";
    }
}

document.getElementById("save").addEventListener("click", async () => {
    try {
        const url = new URL(urlInput.value.trim());

        const local = [
            "localhost", "127.0.0.1", "[::1]"
        ].includes(url.hostname);

        if (
            url.protocol !== "https:" &&
            !(local && url.protocol === "http:")
        ) {
            throw new Error(
                "Remote servers must use HTTPS."
            );
        }

        if (
            url.username || url.password ||
            url.search || url.hash ||
            url.pathname !== "/"
        ) {
            throw new Error(
                "Enter a server origin without credentials or a path."
            );
        }

        const stored = await chrome.storage.local.get("apiKey");
        const key = keyInput.value.trim() || stored.apiKey;

        if (!key) {
            throw new Error("Enter the staff API key.");
        }

        await chrome.storage.local.set({
            apiKey: key,
            apiUrl: url.origin
        });

        keyInput.value = "";
        message.textContent = "Settings saved successfully.";
    } catch (error) {
        message.textContent = error.message;
    }
});

document.getElementById("clear").addEventListener("click", async () => {
    await chrome.storage.local.remove("apiKey");
    keyInput.value = "";
    message.textContent = "API key removed.";
});

initialize();
