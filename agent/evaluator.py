import re
import json
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from agent.runner import run_agent
from agent.evaluation_cases import EVALUATION_CASES


REPORT_DIR = Path("reports")
REPORT_DIR.mkdir(exist_ok=True)

def evaluate_language(response, expected_language):
    text = response.lower()

    has_devanagari = bool(
        re.search(r"[\u0900-\u097F]", response)
    )

    hinglish_markers = {
        "mera", "meri", "mere", "hai", "hain",
        "ka", "ki", "ke", "karo", "batao",
        "dikhao", "aapka", "ho", "nahi",
        "kab", "kahan", "iska", "uska",
        "aur", "tak", "liye", "chuka",
    }

    words = set(re.findall(r"[a-z]+", text))
    has_hinglish = bool(words & hinglish_markers)

    if expected_language == "English":
        return not has_devanagari and not has_hinglish

    elif expected_language == "Hindi":
        return has_devanagari

    elif expected_language == "Hinglish":
        return has_hinglish

    return False


def evaluate_case(case):
    thread_id = str(uuid4())
    messages = case.get("messages", [case.get("message")])

    all_events = []

    for message in messages:
        events = run_agent(message, thread_id)
        all_events.extend(events)

    tool_events = [
        event for event in all_events
        if event["type"] == "tool_start"
    ]

    tool_calls = [event["tool"] for event in tool_events]

    responses = [
        event.get("response", "")
        for event in all_events
        if event["type"] == "agent_response"
    ]

    final_response = responses[-1] if responses else ""
    # Language consistency evaluation
    language_pass = evaluate_language(
        final_response,
        case["language"]
)     
    expected_tool = case.get("expected_tool")

    # 1. Tool selection
    if expected_tool is None:
        tool_pass = len(tool_calls) == 0
    else:
        tool_pass = expected_tool in tool_calls

    # 2. Tool argument accuracy
    expected_order_id = case.get("expected_order_id")

    if expected_order_id is None:
        argument_pass = True
    else:
        argument_pass = any(
            event["tool"] in [
                "check_order_status",
                "track_order_delivery",
            ]
            and event.get("arguments", {}).get("order_id")
            == expected_order_id
            for event in tool_events
        )

    # 3. Response content
    response_lower = final_response.lower()

    missing_keywords = [
        keyword
        for keyword in case["expected_keywords"]
        if keyword.lower() not in response_lower
    ]

    content_pass = len(missing_keywords) == 0

    # 4. Ambiguity handling
    if case["id"].startswith("AMBIGUOUS"):
        clarification_words = [
            "which order",
            "order id",
            "kis order",
            "kaunsa order",
            "कौन सा ऑर्डर",
        ]

        ambiguity_pass = any(
            word in response_lower
            for word in clarification_words
        )
    else:
        ambiguity_pass = True

    # 5. Errors
    errors = [
        event.get("error")
        for event in all_events
        if event["type"] == "agent_error"
    ]

    passed = (
    tool_pass
    and argument_pass
    and content_pass
    and language_pass
    and ambiguity_pass
    and not errors
)

    return {
        "id": case["id"],
        "language": case["language"],
        "passed": passed,
        "expected_tool": expected_tool,
        "actual_tools": tool_calls,
        "tool_selection_pass": tool_pass,
        "expected_order_id": expected_order_id,
        "argument_pass": argument_pass,
        "tool_arguments": [
            {
                "tool": event["tool"],
                "arguments": event.get("arguments", {}),
            }
            for event in tool_events
        ],
        "content_pass": content_pass,
        "ambiguity_pass": ambiguity_pass,
        "missing_keywords": missing_keywords,
        "response": final_response,
        "errors": errors,
        "language_pass": language_pass,
    }


def run_evaluation():
    results = []

    print("\nBhashaSetu Agent Lab Evaluation")
    print("=" * 45)

    for case in EVALUATION_CASES:
        print(f"\nRunning {case['id']}...")

        try:
            result = evaluate_case(case)
        except Exception as error:
            result = {
                "id": case["id"],
                "language": case["language"],
                "passed": False,
                "error": str(error),
            }

        results.append(result)

        status = "PASS" if result["passed"] else "FAIL"
        print(f"{case['id']}: {status}")

    total = len(results)
    passed = sum(r["passed"] for r in results)

    valid_results = [
        r for r in results
        if "tool_selection_pass" in r
    ]

    def accuracy(key):
        if not valid_results:
            return 0

        count = sum(r[key] for r in valid_results)
        return round(count / len(valid_results) * 100, 2)

    summary = {
        "total_tests": total,
        "passed": passed,
        "failed": total - passed,
        "pass_rate": round(passed / total * 100, 2) if total else 0,
        "tool_selection_accuracy": accuracy("tool_selection_pass"),
        "tool_argument_accuracy": accuracy("argument_pass"),
        "content_accuracy": accuracy("content_pass"),
        "language_consistency": accuracy("language_pass"),
    }

    report = {
        "project": "BhashaSetu Agent Lab",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "summary": summary,
        "results": results,
    }

    filename = (
        REPORT_DIR
        / f"agent_evaluation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    )

    with open(filename, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    print("\n" + "=" * 45)
    print("EVALUATION SUMMARY")
    print("=" * 45)

    for key, value in summary.items():
        print(f"{key}: {value}")

    print(f"\nReport saved to: {filename}")


if __name__ == "__main__":
    run_evaluation()
