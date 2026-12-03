
import json
from pathlib import Path

for dataset in ["core", "challenge"]:
    path = Path(f"results/{dataset}_evaluation_results.json")

    with open(path, "r", encoding="utf-8") as file:
        results = json.load(file)

    print(f"\n{'=' * 60}")
    print(f"{dataset.upper()} - CLARIFICATION AND UNSUPPORTED CASES")
    print("=" * 60)

    for item in results:
        if item["category"] in ["clarification", "unsupported"]:
            print(f"\nID: {item['id']}")
            print("Query:", item["query"])
            print("Category:", item["category"])
            print("Predicted tool:", item["predicted_tool"])
            print("Status:", item["status"])
            print("Response:", item.get("response_text", ""))
