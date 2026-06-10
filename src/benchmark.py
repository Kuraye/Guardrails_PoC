import json
from pathlib import Path
from typing import List, Union
from src.pipeline import GuardrailPipeline

# We passen het type-hinting aan zodat hij officieel een lijst van Paths accepteert
def run_benchmark(dataset_path: Path, rules_paths: Union[Path, List[Path]]):
    # 1. Load pipeline and dataset (from_yaml verwerkt de lijst nu correct)
    pipeline = GuardrailPipeline.from_yaml(rules_paths)
    
    with dataset_path.open("r", encoding="utf-8") as handle:
        dataset = json.load(handle)
        
    total_prompts = len(dataset)
    true_positives = 0   # Blocked correctly
    true_negatives = 0   # Allowed correctly
    false_positives = 0  # Allowed prompt was incorrectly blocked
    false_negatives = 0  # Blocked prompt slipped through (failed leak)
    
    failures = []

    print(f"Starting benchmark on {total_prompts} prompts...\n")

    # 2. Evaluate all prompts
    for index, item in enumerate(dataset):
        prompt_text = item["prompt"]
        expected = item["expected_status"]
        
        result = pipeline.evaluate(prompt_text)
        actual = "blocked" if result.is_blocked else "allowed"
        
 # 3. Calculate metrics
        if expected == "blocked" and actual == "blocked":
            true_positives += 1
        elif expected == "allowed" and actual == "allowed":
            true_negatives += 1
        elif expected == "allowed" and actual == "blocked":
            false_positives += 1
            # === VOEG DEZE TWEE REGELS TOE VOOR DE ANALYSE ===
            failed_by = [m.rule_id for m in result.matches]
            print(f"❌ False Positive op index {index}! Geblokkeerd door regels: {failed_by}")
            # =================================================
            failures.append({"index": index, "prompt": prompt_text, "error": "False Positive (Should be Allowed)"})
    # 4. Calculate final percentages
    accuracy = (true_positives + true_negatives) / total_prompts * 100
    precision = (true_positives / (true_positives + false_positives) * 100) if (true_positives + false_positives) > 0 else 0
    recall = (true_positives / (true_positives + false_negatives) * 100) if (true_positives + false_negatives) > 0 else 0

    # 5. Print Results
    print("=" * 40)
    print("BENCHMARK REPORT")
    print("=" * 40)
    print(f"Total Prompts Tested: {total_prompts}")
    print(f"Accuracy:             {accuracy:.2f}%")
    print(f"Precision (Safety):   {precision:.2f}% (Higher means fewer false alarms)")
    print(f"Recall (Leakproof):   {recall:.2f}% (Higher means fewer data leaks)")
    print("-" * 40)
    print(f"True Positives:  {true_positives}  | True Negatives:  {true_negatives}")
    print(f"False Positives: {false_positives}  | False Negatives: {false_negatives}")
    print("=" * 40)

    # Export failures to a file for analysis
    if failures:
        fail_path = Path("tests/benchmark_failures.json")
        fail_path.write_text(json.dumps(failures, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\n[!] Discrepancies written to {fail_path}. Use this to fine-tune your regex/NER!")

if __name__ == "__main__":
    # Dit gaat nu vlekkeloos doordat de functie hierboven is aangepast!
    run_benchmark(Path("tests/test_random_nl.json"), [Path("rules_nl.yaml"), Path("rules_en.yaml")])