
import json
import time
from pathlib import Path

from llm.model import client, model_name
from tools.tool_schemas import TOOL_SCHEMAS
from google.genai import types


# --------------------------------------------------
# 1. LOAD DATASET
# --------------------------------------------------

DATASET_PATH = Path("data/tasks.json")
RESULTS_PATH = Path("results/evaluation_results.json")

with open(DATASET_PATH, "r", encoding="utf-8") as file:
    tasks = json.load(file)


# --------------------------------------------------
# 2. REGISTER GEMINI TOOLS
# --------------------------------------------------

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


# --------------------------------------------------
# 3. GET MODEL PREDICTION
# --------------------------------------------------

def predict_tool(query):

    response = client.models.generate_content(
        model=model_name,
        contents=query,
        config=config
    )

    if not response.candidates:
        raise ValueError("Gemini returned no candidates.")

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


# --------------------------------------------------
# 4. CLASSIFY PREDICTION
# --------------------------------------------------

def classify_prediction(task, prediction):

    expected_tool = task["expected_tool"]
    expected_arguments = task["expected_arguments"]

    predicted_tool = prediction["tool"]
    predicted_arguments = prediction["arguments"]

    if expected_tool is None:

        if predicted_tool is None:
            return "correct"

        return "incorrect_refusal"

    if predicted_tool is None:
        return "missed_tool"

    if predicted_tool != expected_tool:
        return "wrong_tool"

    if predicted_arguments != expected_arguments:
        return "wrong_arguments"

    return "correct"


# --------------------------------------------------
# 5. EVALUATE DATASET
# --------------------------------------------------

def evaluate():

    results = []

    for index, task in enumerate(tasks):

        # Respect Gemini API rate limits
        if index > 0:
            print("\nWaiting 5 seconds to respect API rate limits...")
            time.sleep(5)

        print(f"\nEvaluating {task['id']}: {task['query']}")

        result = {
            "id": task["id"],
            "query": task["query"],
            "language": task["language"],
            "category": task["category"],
            "expected_tool": task["expected_tool"],
            "expected_arguments": task["expected_arguments"]
        }

        try:

            prediction = predict_tool(task["query"])

            status = classify_prediction(task, prediction)

            result.update({
                "predicted_tool": prediction["tool"],
                "predicted_arguments": prediction["arguments"],
                "status": status,
                "tool_correct": status == "correct",
                "arguments_correct": (
                    prediction["tool"] == task["expected_tool"]
                    and prediction["arguments"] == task["expected_arguments"]
                    if task["expected_tool"] is not None
                    else None
                ),
                "error": None
            })

            print("Predicted tool:", prediction["tool"])
            print("Predicted arguments:", prediction["arguments"])
            print("Status:", status)

        except Exception as error:

            result.update({
                "predicted_tool": None,
                "predicted_arguments": {},
                "status": "api_error",
                "tool_correct": None,
                "arguments_correct": None,
                "error": str(error)
            })

            print("API / execution error:", error)

        results.append(result)

    return results


# --------------------------------------------------
# 6. CALCULATE METRICS
# --------------------------------------------------

def calculate_metrics(results):

    successful = [
        result for result in results
        if result["status"] != "api_error"
    ]

    total = len(results)
    successful_count = len(successful)
    failed_count = total - successful_count

    print("\n" + "=" * 50)
    print("BHASHASETU - EVALUATION SUMMARY")
    print("=" * 50)

    print("Total test cases:", total)
    print("Successful evaluations:", successful_count)
    print("API errors:", failed_count)

    if successful_count == 0:
        print("No successful evaluations available.")
        return

    correct = sum(
        result["tool_correct"] for result in successful
    )

    tool_accuracy = correct / successful_count * 100

    print(f"\nTool selection accuracy: {tool_accuracy:.2f}%")

    tool_call_results = [
        result for result in successful
        if result["expected_tool"] is not None
    ]

    if tool_call_results:

        argument_correct = sum(
            result["arguments_correct"]
            for result in tool_call_results
        )

        argument_accuracy = (
            argument_correct / len(tool_call_results)
        ) * 100

        print(
            f"Argument exact-match accuracy: "
            f"{argument_accuracy:.2f}%"
        )

    no_tool_results = [
        result for result in successful
        if result["expected_tool"] is None
    ]

    if no_tool_results:

        no_tool_correct = sum(
            result["tool_correct"]
            for result in no_tool_results
        )

        no_tool_accuracy = (
            no_tool_correct / len(no_tool_results)
        ) * 100

        print(f"No-tool accuracy: {no_tool_accuracy:.2f}%")

    print("\nError classification:")

    statuses = [
        "correct",
        "wrong_tool",
        "missed_tool",
        "wrong_arguments",
        "incorrect_refusal",
        "api_error"
    ]

    for status in statuses:

        count = sum(
            result["status"] == status
            for result in results
        )

        print(f"{status}: {count}")


# --------------------------------------------------
# 7. SAVE RESULTS
# --------------------------------------------------

if __name__ == "__main__":

    evaluation_results = evaluate()

    calculate_metrics(evaluation_results)

    RESULTS_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(RESULTS_PATH, "w", encoding="utf-8") as file:

        json.dump(
            evaluation_results,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("\nResults saved to:", RESULTS_PATH)
