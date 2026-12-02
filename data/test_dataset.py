
import json
from pathlib import Path

DATASET_PATH = Path("data/tasks.json")

with open(DATASET_PATH, "r", encoding="utf-8") as file:
    tasks = json.load(file)

print("BHASHASETU - DATASET VALIDATION")
print("=" * 40)

print("Total test cases:", len(tasks))

# Check unique IDs
ids = [task["id"] for task in tasks]
assert len(ids) == len(set(ids)), "Duplicate task IDs found!"

# Check required fields
required_fields = {
    "id",
    "query",
    "language",
    "category",
    "expected_tool",
    "expected_arguments"
}

for task in tasks:
    assert required_fields.issubset(task.keys()), (
        f"Missing fields in {task['id']}"
    )

    if task["category"] == "no_tool":
        assert task["expected_tool"] is None
        assert task["expected_arguments"] == {}

    elif task["category"] == "tool_call":
        assert task["expected_tool"] is not None

# Count language categories
print("\nLanguage distribution:")

for language in sorted(set(task["language"] for task in tasks)):
    count = sum(
        task["language"] == language for task in tasks
    )
    print(f"{language}: {count}")

# Count task categories
tool_calls = sum(t["category"] == "tool_call" for t in tasks)
no_tool = sum(t["category"] == "no_tool" for t in tasks)

print("\nTask distribution:")
print("Tool calling:", tool_calls)
print("No tool:", no_tool)

print("\nDataset validation successful!")
