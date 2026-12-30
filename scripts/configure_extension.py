from pathlib import Path

path = Path("browser-extension/options.html")
source = path.read_text(encoding="utf-8-sig")

if 'id="api-url"' not in source:
    source = source.replace(
        '<label for="api-key">',
        '''<label for="api-url">Detection server address</label>
        <input
            id="api-url"
            type="url"
            placeholder="https://phishguard.company.example"
            value="http://127.0.0.1:8000"
        >

        <label for="api-key">'''
    )

path.write_text(source, encoding="utf-8")

path = Path("browser-extension/background.js")
source = path.read_text(encoding="utf-8-sig")

source = source.replace(
    'const API = "http://127.0.0.1:8000";',
    '''async function getApiUrl() {
    const stored = await chrome.storage.local.get("apiUrl");
    return stored.apiUrl || "http://127.0.0.1:8000";
}'''
)

source = source.replace("${API}", "${await getApiUrl()}")

path.write_text(source, encoding="utf-8")
print("Configurable API server implemented.")
