from pathlib import Path
import json
import os
from datetime import datetime

RESULT_FILE = Path("guardrail-resultaat.json")

def log_overtreding(prompt: str, evaluate_result):
    """Slaat ALLEEN metadata en de reden van de overtreding op. De prompt zelf wordt direct weggegooid."""
    
    # We halen alleen de ID's en categorieën van de regels op (bijv. "visa_card" en "Credit Card")
    # De exacte matched_text (de creditcard zelf) slaan we dus OOK NIET op!
    redenen = [
        {
            "rule_id": m.rule_id,
            "category": m.category
        }
        for m in evaluate_result.matches
    ]
    
    # Bouw het anonieme log-object op
    nieuw_resultaat = {
        "timestamp": datetime.now().isoformat(),
        "user": "Brave_ChatGPT_User",  # Te koppelen aan enterprise-login in productie
        "status": evaluate_result.status,
        "redenen": redenen
    }
    
    # Bestandsafhandeling (blijft hetzelfde)
    bestaande_data = []
    if RESULT_FILE.exists() and os.path.getsize(RESULT_FILE) > 0:
        with open(RESULT_FILE, "r", encoding="utf-8") as f:
            try:
                bestaande_data = json.load(f)
                if not isinstance(bestaande_data, list):
                    bestaande_data = [bestaande_data]
            except json.JSONDecodeError:
                bestaande_data = []
    
    bestaande_data.append(nieuw_resultaat)
    
    with open(RESULT_FILE, "w", encoding="utf-8") as f:
        json.dump(bestaande_data, f, indent=4, ensure_ascii=False)
        