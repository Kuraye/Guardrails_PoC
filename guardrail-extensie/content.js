// --- HULPFUNCTIE: DIEPE SCAN VAN OBJECTEN ---
function findPromptInObject(obj) {
    if (!obj || typeof obj !== 'object') return null;
    if (obj.parts && Array.isArray(obj.parts) && typeof obj.parts[0] === 'string') {
        return obj.parts[0];
    }
    for (let key in obj) {
        if (obj.hasOwnProperty(key)) {
            let found = findPromptInObject(obj[key]);
            if (found) return found;
        }
    }
    return null;
}

// --- HULPFUNCTIE: COMMUNICATIE VIA WINDOW EVENT BRIDGE (MET USER-INFO) ---
async function checkGuardrailBackend(userPrompt) {
    console.log("=== ENTERPRISE GUARDRAIL INTERCEPTIE ===");
    console.log("Onderschepte tekst:", userPrompt);

    let currentUser = "Onbekende_Gebruiker";
    try {
        // ChatGPT gebruikt vaak een user-avatar of profielknop met tekst/alt-tags
        const profileElement = document.querySelector('button[aria-label*="User menu"], img[alt*="User avatar"], div[class*="user-name"]');
        if (profileElement) {
            const label = profileElement.getAttribute('aria-label') || profileElement.getAttribute('alt') || profileElement.innerText;
            // Haal overbodige tekst weg als die er staat (bijv. "User menu voor Jan de Vries" -> "Jan de Vries")
            currentUser = label.replace("User menu for ", "").replace("User avatar of ", "").trim();
        }
    } catch (e) {
        console.error("Kon gebruikersnaam niet uitlezen uit DOM:", e);
    }

    return new Promise((resolve) => {
        const responseHandler = (event) => {
            if (event.source === window && event.data && event.data.type === "FROM_GUARDRAIL_RESPONSE") {
                window.removeEventListener("message", responseHandler);
                console.log("Resultaat van Python Guardrail:", event.data.result);
                
                if (event.data.result && event.data.result.is_blocked) {
                    const match = event.data.result.matches[0];
                    alert(`DATA LOSS PREVENTION TOOL BLOKKADE:\n\nGevoelige PII-data gedetecteerd: ${match.category}\n\nGematchte tekst: "${match.text}"`);
                    resolve(true);
                } else {
                    resolve(false);
                }
            }
        };

        window.addEventListener("message", responseHandler);

        // We sturen nu de prompt ÉN de echte gebruikersnaam mee naar de bridge!
        window.postMessage({ 
            type: "TO_GUARDRAIL_SCAN", 
            prompt: userPrompt,
            user: currentUser  // <-- HIER GAAT DE GEBRUIKER RECHTSOOR
        }, "*");
    });
}

// --- 1. ONDERSCHEP FETCH ---
window._originalFetch = window.fetch;
window.fetch = async function(...args) {
    let url = args[0];
    let config = args[1];
    const urlString = typeof url === "string" ? url : (url && url.url ? url.url : "");

    if (urlString && (urlString.includes("/sentinel/") || urlString.includes("/backend-api/")) && config && config.body) {
        try {
            let bodyText = typeof config.body === "string" ? config.body : "";
            if (!bodyText && config.clone) bodyText = await config.clone().text();

            if (bodyText) {
                const payload = JSON.parse(bodyText);
                const userPrompt = findPromptInObject(payload);
                if (userPrompt && userPrompt.trim().length > 0) {
                    const shouldBlock = await checkGuardrailBackend(userPrompt);
                    if (shouldBlock) {
                        throw new Error("Blocked by Enterprise Policy.");
                    }
                }
            }
        } catch (err) {
            if (err.message === "Blocked by Enterprise Policy.") throw err;
        }
    }
    return window._originalFetch.apply(this, args);
};

// --- 2. ONDERSCHEP XMLHTTPREQUEST (XHR) ---
const originalXHRSend = XMLHttpRequest.prototype.send;
XMLHttpRequest.prototype.send = function(body) {
    if (body && typeof body === "string") {
        try {
            const payload = JSON.parse(body);
            const userPrompt = findPromptInObject(payload);
            
            if (userPrompt && userPrompt.trim().length > 0) {
                checkGuardrailBackend(userPrompt).then(shouldBlock => {
                    if (shouldBlock) {
                        this.abort();
                        console.log("❌ XHR Request succesvol gesaboteerd wegens PII!");
                    }
                });
            }
        } catch (e) {}
    }
    return originalXHRSend.apply(this, arguments);
};

const originalXHROpen = XMLHttpRequest.prototype.open;
XMLHttpRequest.prototype.open = function(method, url) {
    this._url = url;
    return originalXHROpen.apply(this, arguments);
};

console.log("🛡️ Dual-Gate Enterprise Guardrail (Fetch + XHR) actief!");