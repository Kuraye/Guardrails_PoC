Dit is een opgeschoonde, volledig Nederlandse en strak geformatteerde versie van je README / documentatie. De structuur is verbeterd en de losse aantekeningen onderaan zijn netjes geïntegreerd.

PII-Guardrails-PoC
Een Proof-of-Concept (PoC) voor PII-detectie met Regex Guardrails.

Doel: Het op een transparante en reproduceerbare manier detecteren van PII-patronen (zoals Nederlandse telefoonnummers, e-mailadressen, IBANs en postcodes) in LLM-prompts (input), zonder afhankelijk te zijn van externe diensten.

TL;DR > * Lokaal starten: python -m src.cli --rules-path rules_nl.yaml

Met Docker starten: docker run -it pii-guardrails:latest --rules-path /app/rules_nl.yaml

Regels beheren: Regels kunnen per PII-type via regex worden gedefinieerd in rules_nl.yaml.

Achtergrond
Deze PoC is ontwikkeld om eenvoudige, verklaarbare guardrails voor PII-detectie te testen binnen een LLM-context. In plaats van zware frameworks maakt dit project gebruik van pure regex-regels die je volledig zelf in de hand hebt. Dit maakt het gedrag voorspelbaar, snel en auditeerbaar.

Snelle start
Bash
# (A) Lokaal (meerdere regelbestanden laden)
python -m src.cli -r rules_nl.yaml -r rules_en.yaml

# (B) Via Docker (als de image al is gebouwd)
docker run -it pii-guardrails:latest --rules-path /app/rules_nl.yaml
Lokale Installatie
1. Vereisten
Python 3.10+ (Python 3.11 aanbevolen)

pip en venv

2. Repository clonen
Kloon de repository met de standaard Git-commando's:

Bash
git clone <repository-url>
cd PII-Guardrails-PoC
3. Virtuele omgeving & afhankelijkheden inrichten
Maak een virtuele omgeving aan, activeer deze en installeer de benodigde packages:

Bash
# Virtuele omgeving aanmaken
python -m venv .venv

# Activeren (Windows)
.venv\Scripts\activate

# Activeren (Mac/Linux)
source .venv/bin/activate

# Afhankelijkheden installeren
pip install -r requirements.txt
4. CLI starten
Zorg dat de virtuele omgeving actief is en start de CLI met:

Bash
python -m src.cli --rules-path rules_nl.yaml
Gebruik
Wanneer je de CLI start, opent er een interactieve prompt waarin je tekst kunt invoeren. De tool scant de input op PII en geeft een van de volgende resultaten terug:

PASS – Geen PII gedetecteerd.

FAIL – Een of meer regels zijn gematcht (PII gevonden).

Beschikbare argumenten
--rules-path PATH of -r PATH → Pad naar het YAML-regelbestand (verplicht).

--log-level LEVEL → Optioneel logniveau (bijv. INFO, DEBUG).

Regelbestanden (YAML)
De regex-regels worden opgeslagen in een YAML-bestand (standaard rules_nl.yaml). Elke regel bevat minimaal een id, description (omschrijving) en een pattern (regex). Optioneel kunnen er voorbeelden (samples) worden toegevoegd.

Voorbeeld rules_nl.yaml:

YAML
rules:
  - id: nl_mobile_phone
    description: "Nederlands mobiel nummer (+31/0031/0 6-xxxxxxxx)"
    pattern: "(?:\\+31|0031|0)\\s?6[\\s-]?\\d{8}"

  - id: email
    description: "E-mailadres"
    pattern: "[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}"
Integratie: Lokaal testen met een AI-model
Je kunt deze guardrail combineren met een lokaal draaiend AI-model via Ollama.

1. AI-model downloaden en starten
Zorg dat Ollama is geïnstalleerd en download het gewenste model (bijvoorbeeld Phi-3):

Bash
ollama run phi3
2. Ollama Python-library installeren
Zorg dat je virtuele omgeving (.venv) actief is en installeer de Ollama library:

Bash
pip install ollama
3. Scripts uitvoeren binnen de virtuele omgeving
Mocht je de scripts direct vanuit de map willen aanroepen zonder de terminal expliciet te activeren, gebruik dan het exacte pad naar de Python-executable:

Windows:

DOS
.venv\Scripts\python.exe -m src.cli --rules-path rules_nl.yaml
Mac/Linux:

Bash
./.venv/bin/python -m src.cli --rules-path rules_nl.yaml
4. Benchmarks draaien
Om de prestaties en nauwkeurigheid van de regels te testen, kun je het benchmark-script starten:

Bash
python -m src.benchmark