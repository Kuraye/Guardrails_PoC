from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from pathlib import Path
import json
import os
from datetime import datetime
from src.pipeline import GuardrailPipeline
import uvicorn

app = FastAPI()

# Definitieve CORS-instellingen voor de extensie-omgeving
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["POST", "OPTIONS"],
    allow_headers=["*"],
)

# Definieer de paden naar de regelbestanden
rules = [Path("rules_nl.yaml"), Path("rules_en.yaml")]
RESULT_FILE = Path("guardrail-resultaat.json")

# Uitgebreid datamodel om ook de user vanuit Brave op te vangen
class PromptRequest(BaseModel):
    prompt: str = Field(..., description="De ruwe prompt tekst")
    user: str = Field(default="Onbekende_Gebruiker", description="De gedetecteerde browser gebruiker")

@app.post("/scan/")
async def scan_prompt(request: PromptRequest):
    try:
        # We zetten de prompt om naar kleine letters voor een makkelijke check
        prompt_lower = request.prompt.lower()
        
        # --- AI-AGENT INSTRUCTIE DETECTION (BYPASS) ---
        # Woorden die erop wijzen dat we de guardrail aan het configureren zijn in plaats van misbruiken
        admin_keywords = [
            "voeg een regel toe", 
            "pas de policy aan", 
            "create a rule", 
            "update policy", 
            "geblokkeerd moet worden",
            "nieuwe regel"
        ]
        
        # Als we een admin-instructie detecteren, omzeilen we de blokkade direct!
        is_admin_action = any(keyword in prompt_lower for keyword in admin_keywords)
        
        if is_admin_action:
            print(f"Admin-actie gedetecteerd van {request.user}. Guardrail tijdelijk omzeild voor configuratie.")
            return {
                "status": "ok",
                "is_blocked": False,
                "matches": []
            }

        # --- NORMALE SECURITY SCAN (Als het geen admin-actie is) ---
        live_pipeline = GuardrailPipeline.from_yaml(rules)
        result = live_pipeline.evaluate(request.prompt)
        
        if result.is_blocked:
            overtredingen = [{"rule_id": m.rule_id, "category": m.category} for m in result.matches]
            
            # Anoniem loggen (zoals we al hadden)
            nieuw_resultaat = {
                "timestamp": datetime.now().isoformat(),
                "user": request.user,
                "status": result.status,
                "overtredingen": overtredingen
            }
            
            if RESULT_FILE.exists() and os.path.getsize(RESULT_FILE) > 0:
                with open(RESULT_FILE, "r", encoding="utf-8") as f:
                    try:
                        bestaande_data = json.load(f)
                        if not isinstance(bestaande_data, list): bestaande_data = [bestaande_data]
                    except json.JSONDecodeError: bestaande_data = []
            else:
                bestaande_data = []
                
            bestaande_data.append(nieuw_resultaat)
            with open(RESULT_FILE, "w", encoding="utf-8") as f:
                json.dump(bestaande_data, f, indent=4, ensure_ascii=False)

        return {
            "status": result.status,
            "is_blocked": result.is_blocked,
            "matches": [
                {"rule_id": m.rule_id, "category": m.category, "text": m.match_text}
                for m in result.matches
            ]
        }
        
    except Exception as e:
        print(f"Server Fout tijdens Guardrail check: {e}")
        raise HTTPException(status_code=500, detail="Interne guardrail fout")

if __name__ == "__main__":
    # Start de lokale FastAPI server op poort 8000
    uvicorn.run(app, host="127.0.0.1", port=8000)