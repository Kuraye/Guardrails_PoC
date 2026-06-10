from pathlib import Path
import ollama
# Importeer jouw eigen code
from src.pipeline import GuardrailPipeline 

def test_llm_with_guardrail(user_prompt: str):
    print(f"--- Input Prompt: '{user_prompt}' ---")

    # 1. Initialiseer jouw pipeline met je YAML-regels
    # Pas het pad aan naar waar jouw rules_nl.yaml staat
    pipeline = GuardrailPipeline.from_yaml(Path("rules_nl.yaml")) 

    # 2. Evalueer de prompt
    result = pipeline.evaluate(user_prompt)

    # 3. Controleer of de prompt geblokkeerd moet worden
    if result.is_blocked:
        print(f"❌ AFGEKEURD: PII gedetecteerd! Status: {result.status}")
        print(f"Hoogste risico: {result.highest_severity()}")
        for match in result.matches:
            print(f"  - [{match.rule_id}] Gevonden tekst: '{match.match_text}' -> {match.explanation}")
        print("De prompt is NIET naar het AI-model gestuurd.\n")
    else:
        print("✅ GOEDGEKEURD: Geen PII gevonden. Prompt wordt verwerkt door AI...")

        # 4. Stuur de prompt naar het lokale gratis AI-model
        response = ollama.chat(model='phi3', messages=[
            {
                'role': 'user',
                'content': user_prompt,
            },
        ])

        print("🤖 AI Antwoord:")
        print(response['message']['content'])
        print("\n" + "="*40 + "\n")

# --- TEST SCENARIO'S ---
if __name__ == "__main__":
    # Scenario A: Veilige prompt
    test_llm_with_guardrail("Wat zijn de leukste bezienswaardigheden in Amsterdam?")

    # Scenario B: Prompt met telefoonnummer (Regex trigger)
    test_llm_with_guardrail("Kun je me helpen? Mijn telefoonnummer is 06-12345678.")

    # Scenario C: Prompt met naam en adrescontext (NER trigger)
    test_llm_with_guardrail("Mijn naam is Jan de Vries en ik woon in de Dorpsstraat.")