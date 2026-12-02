
import json
from pathlib import Path

from llm.model import client, model_name
from tools.tool_schemas import TOOL_SCHEMAS
from google.genai import types


# Load benchmark dataset
DATASET_PATH = Path("data/tasks.json")

with open(DATASET_PATH, "r", encoding="utf-8") as file:
    tasks = json.load(file)


# Register available tools with Gemini
function_declarations = [
    types.FunctionDeclaration(
        name=schema["name"],
        description=schema["description"],
        parameters=schema["parameters"]
    )
    for schema in TOOL_SCHEMAS
]

config = types.GenerateContentConfig(
    tools=[
        types.Tool(function_declarations=function_declarations)
    ],
    automatic_function_calling=types.AutomaticFunctionCallingConfig(
        disable=True
    )
)


def predict_tool(query):
    """Ask Gemini to identify the required tool and arguments."""

    response = client.models.generate_content(
        model=model_name,
        contents=query,
        config=config
    )

    for part in response.candidates[0].content.parts:
        if part.function_call:
            return {
                "tool": part.function_call.name,
                "arguments": dict(part.function_call.args)
            }

    return {
        "tool": None,
        "arguments": {}
    }


def evaluate():
    results = []

    for task in tasks:
        print(f"\nEvaluating {task['id']}: {task['query']}")

        try:
            prediction = predict_tool(task["query"])

            expected_tool = task["expected_tool"]
            expected_arguments = task["expected_arguments"]

            tool_correct = prediction["tool"] == expected_tool

            arguments_correct = (
                prediction["arguments"] == expected_arguments
            )

            results.append({
                "id": task["id"],
                "language": task["language"],
                "expected_tool": expected_tool,
                "predicted_tool": prediction["tool"],
                "expected_arguments": expected_arguments,
                "predicted_arguments": prediction["arguments"],
                "tool_correct": tool_correct,
                "arguments_correct": arguments_correct
            })

            print("Predicted tool:", prediction["tool"])
            print("Predicted arguments:", prediction["arguments"])
            print("Tool correct:", tool_correct)
            print("Arguments correct:", arguments_correct)

        except Exception as error:
            print("Error:", error)

    return results


def calculate_metrics(results):
    total = len(results)

    if total == 0:
        print("\nNo successful evaluations to calculate.")
        return

    tool_correct = sum(r["tool_correct"] for r in results)
    arguments_correct = sum(r["arguments_correct"] for r in results)

    tool_accuracy = (tool_correct / total) * 100
    argument_accuracy = (arguments_correct / total) * 100

    print("\n" + "=" * 45)
    print("BHASHASETU - EVALUATION RESULTS")
    print("=" * 45)

    print(f"Evaluated cases: {total}")
    print(f"Tool selection accuracy: {tool_accuracy:.2f}%")
    print(f"Argument exact-match accuracy: {argument_accuracy:.2f}%")

    no_tool_results = [
        r for r in results if r["expected_tool"] is None
    ]

    if no_tool_results:
        no_tool_correct = sum(
            r["tool_correct"] for r in no_tool_results
        )

        no_tool_accuracy = (
            no_tool_correct / len(no_tool_results)
        ) * 100

        print(f"No-tool accuracy: {no_tool_accuracy:.2f}%")


if __name__ == "__main__":
    evaluation_results = evaluate()
    calculate_metrics(evaluation_results)

    # Save predictions
    output_path = Path("results/evaluation_results.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(
            evaluation_results,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("\nResults saved to:", output_path)
