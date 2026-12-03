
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

VALID_CATEGORIES = {
    "tool_call",
    "no_tool",
    "clarification"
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

    if category not in VALID_CATEGORIES:
        errors.append(f"{task_id}: Invalid category '{category}'.")

    # Tool-call cases
    if category == "tool_call":

        if expected_tool is None:
            errors.append(f"{task_id}: Tool-call case has no expected tool.")
            continue

        if expected_tool not in VALID_TOOLS:
            errors.append(f"{task_id}: Unknown tool '{expected_tool}'.")
            continue

        if not isinstance(arguments, dict):
            errors.append(f"{task_id}: Arguments must be a dictionary.")
            continue

        if set(arguments.keys()) != VALID_TOOLS[expected_tool]:
            errors.append(f"{task_id}: Arguments do not match tool schema.")

    # No-tool and clarification cases
    elif category in {"no_tool", "clarification"}:

        if expected_tool is not None:
            errors.append(
                f"{task_id}: {category} case should not have an expected tool."
            )

        if arguments != {}:
            errors.append(
                f"{task_id}: {category} case should have empty arguments."
            )

print("BHASHASETU - DATASET QUALITY AUDIT")
print("=" * 40)
print("Total tasks:", len(tasks))
print("Unique IDs:", len(set(ids)))
print("Language distribution:", dict(Counter(
    task["language"] for task in tasks
)))

print("\nCategory distribution:")
print(dict(Counter(
    task.get("category") for task in tasks
)))

if errors:
    print("\nISSUES FOUND:")
    for error in errors:
        print("-", error)
else:
    print("\nAll structural and annotation checks passed!")
