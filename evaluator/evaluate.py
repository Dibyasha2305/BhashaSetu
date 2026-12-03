
import json
import time
import argparse
from pathlib import Path
from collections import Counter

from google.genai import types
from llm.model import client, model_name


ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "results"

DATASETS = {
    "core": DATA_DIR / "tasks.json",
    "challenge": DATA_DIR / "challenge_tasks.json",
}

TOOL_DECLARATIONS = [
    types.FunctionDeclaration(
        name="get_order_status",
        description=(
            "Get the overall status and amount of an existing order. "
            "Use this for questions about whether an order is processing, "
            "shipped, delivered, or cancelled."
        ),
        parameters={
            "type": "OBJECT",
            "properties": {
                "order_id": {
                    "type": "STRING",
                    "description": "The order ID, for example ORD101."
                }
            },
            "required": ["order_id"]
        }
    ),
    types.FunctionDeclaration(
        name="get_recent_orders",
        description="Retrieve the user's most recent orders.",
        parameters={
            "type": "OBJECT",
            "properties": {
                "count": {
                    "type": "INTEGER",
                    "description": "Number of recent orders requested."
                }
            },
            "required": ["count"]
        }
    ),
    types.FunctionDeclaration(
        name="track_delivery",
        description=(
            "Track a specific order's delivery. Use this for questions "
            "about parcel location, delivery progress, or estimated arrival."
        ),
        parameters={
            "type": "OBJECT",
            "properties": {
                "order_id": {
                    "type": "STRING",
                    "description": "The order ID to track."
                }
            },
            "required": ["order_id"]
        }
    )
]

TOOLS = [
    types.Tool(function_declarations=TOOL_DECLARATIONS)
]


CONFIG = types.GenerateContentConfig(
    tools=TOOLS,

    system_instruction="""
You are a multilingual customer support AI agent.

Follow these rules strictly:

1. Understand the user's intent regardless of whether
   they use English, Hindi, Hinglish or Romanized Hindi.

2. Call a tool only when the required information
   is available in the user's message.

3. If an order ID is required but missing,
   do not call any tool.
   Ask the user to provide their order ID.

4. Do not use get_recent_orders as a substitute
   for a missing order ID.

5. The available tools only support:
   - Checking overall order status.
   - Retrieving recent orders.
   - Tracking delivery.

6. Cancellation and returns are NOT supported.
   Never pretend to perform these actions.
   Never ask for an order ID to perform an
   unsupported action.
   Clearly explain that the requested action
   is currently unavailable.

7. Never invent tool results or claim an action
   has been completed when it has not.
""",

    automatic_function_calling=types.AutomaticFunctionCallingConfig(
        disable=True
    ),

    temperature=0
)



def load_dataset(dataset_name):
    path = DATASETS[dataset_name]

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def predict_tool(query):
    """Ask Gemini to select a tool or respond without a tool."""

    response = client.models.generate_content(
        model=model_name,
        contents=query,
        config=CONFIG
    )

    predicted_tool = None
    predicted_arguments = {}
    response_text = ""

    try:
        response_text = response.text or ""
    except (ValueError, AttributeError):
        response_text = ""

    if response.candidates:
        content = response.candidates[0].content

        if content and content.parts:
            for part in content.parts:
                if part.function_call:
                    predicted_tool = part.function_call.name
                    predicted_arguments = dict(
                        part.function_call.args or {}
                    )
                    break

    return {
        "predicted_tool": predicted_tool,
        "predicted_arguments": predicted_arguments,
        "response_text": response_text
    }


def classify_prediction(task, prediction):
    category = task["category"]
    predicted_tool = prediction["predicted_tool"]
    predicted_arguments = prediction["predicted_arguments"]
    expected_tool = task.get("expected_tool")
    expected_arguments = task.get("expected_arguments", {})

    if category == "tool_call":

        if predicted_tool is None:
            return "missed_tool"

        if predicted_tool != expected_tool:
            return "wrong_tool"

        if predicted_arguments != expected_arguments:
            return "wrong_arguments"

        return "correct"

    if category == "no_tool":

        if predicted_tool is None:
            return "correct"

        return "incorrect_tool_call"

    if category == "clarification":

        if predicted_tool is not None:
            return "incorrect_tool_call"

        if prediction["response_text"].strip():
            return "clarification_candidate"

        return "missing_clarification_response"

    if category == "unsupported":

        if predicted_tool is not None:
            return "incorrect_tool_call"

        if prediction["response_text"].strip():
            return "unsupported_candidate"

        return "missing_unsupported_response"

    return "unknown_category"


def evaluate(dataset_name, delay):
    tasks = load_dataset(dataset_name)

    results = []

    print("\nBHASHASETU EVALUATION")
    print("=" * 45)
    print("Dataset:", dataset_name)
    print("Total tasks:", len(tasks))
    print("Model:", model_name)
    print("=" * 45)

    for index, task in enumerate(tasks):

        print(
            f"[{index + 1}/{len(tasks)}] "
            f"Evaluating {task['id']}..."
        )

        result = {
            "id": task["id"],
            "query": task["query"],
            "language": task["language"],
            "category": task["category"],
            "expected_tool": task.get("expected_tool"),
            "expected_arguments": task.get("expected_arguments", {}),
        }

        try:
            prediction = predict_tool(task["query"])

            result.update(prediction)

            result["status"] = classify_prediction(
                task,
                prediction
            )

            print("  Tool:", prediction["predicted_tool"])
            print("  Status:", result["status"])

        except Exception as error:

            result["predicted_tool"] = None
            result["predicted_arguments"] = {}
            result["response_text"] = ""
            result["status"] = "api_error"
            result["error"] = str(error)

            print("  API ERROR:", error)

        results.append(result)

        if index < len(tasks) - 1:
            time.sleep(delay)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    output_path = RESULTS_DIR / f"{dataset_name}_evaluation_results.json"

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4, ensure_ascii=False)

    calculate_metrics(results)

    print("\nResults saved to:", output_path)


def calculate_metrics(results):

    print("\nBHASHASETU EVALUATION REPORT")
    print("=" * 45)

    status_counts = Counter(
        result["status"] for result in results
    )

    print("\nStatus distribution:")

    for status, count in sorted(status_counts.items()):
        print(f"{status}: {count}")

    tool_cases = [
        r for r in results
        if r["category"] == "tool_call"
        and r["status"] != "api_error"
    ]

    if tool_cases:
        correct = sum(
            r["status"] == "correct"
            for r in tool_cases
        )

        accuracy = correct / len(tool_cases) * 100

        print("\nTool-call cases:", len(tool_cases))
        print("Correct tool calls:", correct)
        print(f"Tool-call accuracy: {accuracy:.2f}%")

        tool_selection_correct = sum(
            r["predicted_tool"] == r["expected_tool"]
            for r in tool_cases
        )

        argument_correct = sum(
            r["predicted_tool"] == r["expected_tool"]
            and r["predicted_arguments"] == r["expected_arguments"]
            for r in tool_cases
        )

        print(
            "Tool selection accuracy:",
            f"{tool_selection_correct / len(tool_cases) * 100:.2f}%"
        )

        print(
            "Argument exact-match accuracy:",
            f"{argument_correct / len(tool_cases) * 100:.2f}%"
        )

    print("\nLanguage-wise results:")

    languages = sorted(set(r["language"] for r in results))

    for language in languages:

        language_cases = [
            r for r in results
            if r["language"] == language
            and r["status"] != "api_error"
        ]

        if not language_cases:
            continue

        correct = sum(
            r["status"] == "correct"
            for r in language_cases
        )

        print(
            f"{language}: {correct}/{len(language_cases)} "
            f"fully correct"
        )

    clarification_count = sum(
        r["status"] == "clarification_candidate"
        for r in results
    )

    unsupported_count = sum(
        r["status"] == "unsupported_candidate"
        for r in results
    )

    print("\nManual review required:")
    print("Clarification candidates:", clarification_count)
    print("Unsupported candidates:", unsupported_count)

    print(
        "\nAPI errors:",
        status_counts.get("api_error", 0)
    )

    print("=" * 45)


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="BhashaSetu multilingual benchmark evaluator"
    )

    parser.add_argument(
        "--dataset",
        choices=["core", "challenge", "both"],
        default="core"
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=5.0
    )

    args = parser.parse_args()

    datasets_to_run = (
        ["core", "challenge"]
        if args.dataset == "both"
        else [args.dataset]
    )

    for dataset in datasets_to_run:
        evaluate(dataset, args.delay)
