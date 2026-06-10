window.addEventListener("message", (event) => {
    if (event.source !== window || !event.data || event.data.type !== "TO_GUARDRAIL_SCAN") return;

    // Stuur zowel prompt als user door naar background.js
    chrome.runtime.sendMessage({ 
        action: "scan_prompt", 
        prompt: event.data.prompt,
        user: event.data.user // <-- Doorgeven!
    }, (response) => {
        window.postMessage({ 
            type: "FROM_GUARDRAIL_RESPONSE", 
            result: response?.success ? response.data : null 
        }, "*");
    });
});