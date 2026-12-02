
import json
from pathlib import Path
from collections import defaultdict

# Load previously generated evaluation results
RESULTS_PATH = Path("results/evaluation_results.json")

with open(RESULTS_PATH, "r", encoding="utf-8") as file:
    results = json.load(file)


def generate_language_report(results):

    language_groups = defaultdict(list)

    # Group results by language
    for result in results:
        language = result["language"]
        language_groups[language].append(result)

    print("\nBHASHASETU - LANGUAGE-WISE REPORT")
    print("=" * 50)

    for language, group in sorted(language_groups.items()):

        total = len(group)

        tool_correct = sum(
            result["tool_correct"] for result in group
        )

        arguments_correct = sum(
            result["arguments_correct"] for result in group
        )

        tool_accuracy = (tool_correct / total) * 100
        argument_accuracy = (arguments_correct / total) * 100

        no_tool_cases = [
            result for result in group
            if result["expected_tool"] is None
        ]

        print(f"\nLanguage: {language}")
        print("-" * 35)
        print(f"Total cases: {total}")
        print(f"Tool selection accuracy: {tool_accuracy:.2f}%")
        print(f"Argument accuracy: {argument_accuracy:.2f}%")

        if no_tool_cases:
            correct_refusals = sum(
                result["tool_correct"] for result in no_tool_cases
            )

            refusal_accuracy = (
                correct_refusals / len(no_tool_cases)
            ) * 100

            print(f"No-tool accuracy: {refusal_accuracy:.2f}%")


if __name__ == "__main__":
    generate_language_report(results)
