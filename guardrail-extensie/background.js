chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === "scan_prompt") {
        // We sturen prompt en user mee in de JSON naar je Python API
        fetch("http://127.0.0.1:8000/scan/", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ 
                prompt: request.prompt,
                user: request.user || "Onbekende_Gebruiker" // <-- Meesturen naar Python!
            })
        })
        .then(res => res.json())
        .then(data => sendResponse({ success: true, data: data }))
        .catch(err => sendResponse({ success: false, error: err.message }));
        
        return true; 
    }
});