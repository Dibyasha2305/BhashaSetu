
import json
from collections import Counter

with open("data/tasks.json", "r", encoding="utf-8") as file:
    tasks = json.load(file)

for task in tasks:
    print(
        task["id"],
        "|",
        task["language"],
        "|",
        task["query"]
    )

print("\nLANGUAGE COUNTS:")
counts = Counter(task["language"] for task in tasks)

for language, count in counts.items():
    print(f"{language}: {count}")
