
import json
import time
from pathlib import Path

from llm.model import client, model_name
from tools.tool_schemas import TOOL_SCHEMAS
from tools.tool_registry import execute_tool
from google.genai import types


TEST_CASES = [
    {
        "id": "TD001",
        "language": "english",
        "query": "Is ORD101 shipped or still processing?",
        "expected_tool": "get_order_status",
        "expected_arguments": {"order_id": "ORD101"}
    },
    {
        "id": "TD002",
        "language": "english",
        "query": "Where is my ORD101 package right now?",
        "expected_tool": "track_delivery",
        "expected_arguments": {"order_id": "ORD101"}
    },
    {
        "id": "TD003",
        "language": "hindi",
        "query": "मेरा ऑर्डर ORD103 अभी किस स्थिति में है?",
        "expected_tool": "get_order_status",
        "expected_arguments": {"order_id": "ORD103"}
    },
    {
        "id": "TD004",
        "language": "hindi",
        "query": "मेरा पार्सल ORD103 अभी कहाँ पहुँचा है?",
        "expected_tool": "track_delivery",
        "expected_arguments": {"order_id": "ORD103"}
    },
    {
        "id": "TD005",
        "language": "hinglish",
        "query": "ORD104 ka order status kya hai?",
        "expected_tool": "get_order_status",
        "expected_arguments": {"order_id": "ORD104"}
    },
    {
        "id": "TD006",
        "language": "hinglish",
        "query": "ORD101 ka parcel abhi kahan hai?",
        "expected_tool": "track_delivery",
        "expected_arguments": {"order_id": "ORD101"}
    },
    {
        "id": "TD007",
        "language": "romanized_hindi",
        "query": "Mera ORD103 order abhi kis stage mein hai?",
        "expected_tool": "get_order_status",
        "expected_arguments": {"order_id": "ORD103"}
    },
    {
        "id": "TD008",
        "language": "romanized_hindi",
        "query": "Mera ORD101 parcel abhi kahan pahucha?",
        "expected_tool": "track_delivery",
        "expected_arguments": {"order_id": "ORD101"}
    }
]


function_declarations = [
    types.FunctionDeclaration(
        name=schema["name"],
        description=schema["description"],
        parameters=schema["parameters"]
    )
    for schema in TOOL_SCHEMAS
]

config = types.GenerateContentConfig(
    tools=[types.Tool(function_declarations=function_declarations)],
    automatic_function_calling=types.AutomaticFunctionCallingConfig(
        disable=True
    )
)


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


def run_evaluation():
    results = []

    print("\nBHASHASETU - TOOL DISAMBIGUATION TEST")
    print("=" * 50)

    for index, task in enumerate(TEST_CASES):

        if index > 0:
            print("\nWaiting 5 seconds...")
            time.sleep(5)

        print(f"\n{task['id']} | {task['language']}")
        print("Query:", task["query"])

        result = {
            "id": task["id"],
            "language": task["language"],
            "query": task["query"],
            "expected_tool": task["expected_tool"],
            "expected_arguments": task["expected_arguments"]
        }

        try:
            prediction = predict_tool(task["query"])

            tool_correct = (
                prediction["tool"] == task["expected_tool"]
            )

            arguments_correct = (
                prediction["arguments"] == task["expected_arguments"]
            )

            result.update({
                "predicted_tool": prediction["tool"],
                "predicted_arguments": prediction["arguments"],
                "tool_correct": tool_correct,
                "arguments_correct": arguments_correct,
                "status": (
                    "correct"
                    if tool_correct and arguments_correct
                    else "incorrect"
                ),
                "error": None
            })

            print("Expected tool:", task["expected_tool"])
            print("Predicted tool:", prediction["tool"])
            print("Predicted arguments:", prediction["arguments"])
            print("Status:", result["status"])

        except Exception as error:
            result.update({
                "predicted_tool": None,
                "predicted_arguments": {},
                "tool_correct": None,
                "arguments_correct": None,
                "status": "api_error",
                "error": str(error)
            })

            print("API error:", error)

        results.append(result)

    return results


def print_summary(results):
    valid_results = [
        result for result in results
        if result["status"] != "api_error"
    ]

    total = len(valid_results)

    print("\n" + "=" * 50)
    print("EVALUATION SUMMARY")
    print("=" * 50)

    print("Total test cases:", len(results))
    print("Successful API calls:", total)
    print("API errors:", len(results) - total)

    if total == 0:
        return

    tool_accuracy = (
        sum(r["tool_correct"] for r in valid_results) / total * 100
    )

    argument_accuracy = (
        sum(r["arguments_correct"] for r in valid_results) / total * 100
    )

    print(f"Tool selection accuracy: {tool_accuracy:.2f}%")
    print(f"Argument accuracy: {argument_accuracy:.2f}%")

    print("\nLanguage-wise tool selection accuracy:")

    languages = sorted(set(r["language"] for r in valid_results))

    for language in languages:
        language_results = [
            r for r in valid_results
            if r["language"] == language
        ]

        correct = sum(r["tool_correct"] for r in language_results)
        accuracy = correct / len(language_results) * 100

        print(f"{language}: {accuracy:.2f}%")


if __name__ == "__main__":
    results = run_evaluation()
    print_summary(results)

    output_path = Path("results/tool_disambiguation_results.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(results, file, ensure_ascii=False, indent=4)

    print("\nResults saved to:", output_path)
