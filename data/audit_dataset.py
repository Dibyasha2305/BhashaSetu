
import json
from collections import Counter

with open("data/tasks.json", "r", encoding="utf-8") as file:
    tasks = json.load(file)

VALID_LANGUAGES = {
    "english",
    "hindi",
    "hinglish",
    "romanized_hindi"
}

VALID_TOOLS = {
    "get_order_status": {"order_id"},
    "get_recent_orders": {"count"},
    "track_delivery": {"order_id"}
}

errors = []

# Check duplicate IDs
ids = [task["id"] for task in tasks]

if len(ids) != len(set(ids)):
    errors.append("Duplicate task IDs found.")

for task in tasks:
    task_id = task.get("id", "UNKNOWN")
    language = task.get("language")
    category = task.get("category")
    expected_tool = task.get("expected_tool")
    arguments = task.get("expected_arguments")

    if language not in VALID_LANGUAGES:
        errors.append(f"{task_id}: Invalid language label.")

    if expected_tool is None:
        if category != "no_tool":
            errors.append(f"{task_id}: No-tool case has incorrect category.")
        if arguments != {}:
            errors.append(f"{task_id}: No-tool case should have empty arguments.")
    else:
        if category != "tool_call":
            errors.append(f"{task_id}: Tool case has incorrect category.")

        if expected_tool not in VALID_TOOLS:
            errors.append(f"{task_id}: Unknown tool '{expected_tool}'.")
        elif set(arguments.keys()) != VALID_TOOLS[expected_tool]:
            errors.append(f"{task_id}: Arguments do not match tool schema.")

print("BHASHASETU - DATASET QUALITY AUDIT")
print("=" * 40)
print("Total tasks:", len(tasks))
print("Unique IDs:", len(set(ids)))
print("Language distribution:", dict(Counter(t["language"] for t in tasks)))

if errors:
    print("\nISSUES FOUND:")
    for error in errors:
        print("-", error)
else:
    print("\nAll structural and annotation checks passed!")
