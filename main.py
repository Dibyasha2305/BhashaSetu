
import json
import logging
import os
import re
import time
import threading
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from google.genai import types

from llm.model import client, model_name
from tools.tool_registry import execute_tool
from tools.tool_schemas import TOOL_SCHEMAS
from agent.runner import run_agent as execute_agent


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent

DATASET_FILES = {
    "core": PROJECT_ROOT / "data" / "tasks.json",
    "challenge": PROJECT_ROOT / "data" / "challenge_tasks.json",
}

VALID_CATEGORIES = [
    "tool_call",
    "no_tool",
    "clarification",
    "unsupported",
]

app = FastAPI(
    title="BhashaSetu API",
    description="Multilingual tool-calling research platform",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://bhasha-setu-eight.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class PlaygroundRequest(BaseModel):
    language: str = "Hinglish"
    prompt: str = Field(min_length=1, max_length=2000)


class BenchmarkRequest(BaseModel):
    dataset: str = "all"
    limit: Optional[int] = Field(default=None, ge=1, le=60)
    category: Optional[str] = None


class AgentRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    thread_id: str = Field(min_length=1, max_length=100)


# --------------------------------------------------
# GEMINI TOOL CONFIGURATION
# --------------------------------------------------

def build_gemini_tools():
    declarations = []

    for schema in TOOL_SCHEMAS:
        properties = {
            key: types.Schema(
                type=value["type"],
                description=value.get("description", ""),
            )
            for key, value in schema["parameters"]["properties"].items()
        }

        parameters = types.Schema(
            type=schema["parameters"]["type"],
            properties=properties,
            required=schema["parameters"].get("required", []),
        )

        declarations.append(
            types.FunctionDeclaration(
                name=schema["name"],
                description=schema["description"],
                parameters=parameters,
            )
        )

    return [
        types.Tool(function_declarations=declarations)
    ]


GEMINI_TOOLS = build_gemini_tools()


# --------------------------------------------------
# SYSTEM INSTRUCTION
# --------------------------------------------------

SYSTEM_INSTRUCTION = """
You are BhashaSetu, a multilingual customer support AI agent.

Understand:
- English
- Hindi (Devanagari)
- Hinglish
- Romanized Hindi

AVAILABLE TOOLS:

1. get_order_status(order_id)
   Used for general order status enquiries.

   Examples:
   - Where is my order?
   - मेरा ऑर्डर कहाँ है?
   - Mera order kahan hai?

2. get_recent_orders(count)
   Used to list recent orders.

3. track_delivery(order_id)
   Used specifically for delivery tracking, package location,
   or delivery ETA.

RULES:

- For general order status, prefer get_order_status.
- Use track_delivery only for explicit delivery tracking,
  package location, or ETA requests.
- If the order ID is missing, ask the user for it.
- Never guess missing information.
- Do not use get_recent_orders as a substitute for another tool.
- Order cancellation and returns are unsupported.
- Do not invent tool results.
- Respond naturally in the user's language.
IMPORTANT TOOL SELECTION RULES:
- Use get_order_status for general order status enquiries.
- Use track_delivery when the user asks about package location,
  delivery progress, delivery ETA, whether a parcel has arrived,
  or whether an order has reached the customer.
- Phrases such as "has it reached the customer",
  "has my parcel arrived", "where is my package",
  and "when will it be delivered" indicate track_delivery.
- Do not use get_order_status when the user's primary intent
  is explicitly about delivery progress or arrival.
"""


# --------------------------------------------------
# GEMINI REQUEST PACING + RETRIES
# --------------------------------------------------

# Gemini free-tier RPM is limited. A 4.2-second interval keeps this
# process below 15 requests/minute when requests are made sequentially.
REQUEST_INTERVAL_SECONDS = float(
    os.getenv("BHASHASETU_REQUEST_INTERVAL_SECONDS", "5.0")
)
MAX_RATE_LIMIT_RETRIES = int(
    os.getenv("BHASHASETU_MAX_RATE_LIMIT_RETRIES", "4")
)

_gemini_request_lock = threading.Lock()
_last_gemini_request_at = 0.0


def _retry_after_seconds(error_text: str) -> float:
    """Extract Gemini's suggested retry delay from its error message."""
    patterns = [
        r"retry in\s+([0-9]+(?:\.[0-9]+)?)s",
        r"retryDelay[\'\"]?\s*:\s*[\'\"]([0-9]+(?:\.[0-9]+)?)s",
    ]

    for pattern in patterns:
        match = re.search(pattern, error_text, re.IGNORECASE)
        if match:
            return float(match.group(1))

    return 0.0


def generate_content_with_retry(**kwargs):
    """
    Send a Gemini request with process-wide pacing and automatic 429 retries.
    The lock also prevents simultaneous requests from separate API calls
    from exceeding the configured request rate.
    """
    global _last_gemini_request_at

    with _gemini_request_lock:
        for attempt in range(MAX_RATE_LIMIT_RETRIES + 1):
            elapsed = time.monotonic() - _last_gemini_request_at
            wait_for = REQUEST_INTERVAL_SECONDS - elapsed

            if wait_for > 0:
                time.sleep(wait_for)

            _last_gemini_request_at = time.monotonic()

            try:
                return client.models.generate_content(**kwargs)

            except Exception as error:
                error_text = str(error)
                is_rate_limit = (
                    "429" in error_text
                    or "RESOURCE_EXHAUSTED" in error_text.upper()
                    or "RATE LIMIT" in error_text.upper()
                )

                if not is_rate_limit or attempt >= MAX_RATE_LIMIT_RETRIES:
                    raise

                suggested_wait = _retry_after_seconds(error_text)
                fallback_wait = min(60.0, 5.0 * (2 ** attempt))
                wait_seconds = max(suggested_wait, fallback_wait)

                logger.warning(
                    "Gemini rate limit reached. Retrying in %.1f seconds "
                    "(retry %s/%s).",
                    wait_seconds,
                    attempt + 1,
                    MAX_RATE_LIMIT_RETRIES,
                )
                time.sleep(wait_seconds)

    raise RuntimeError("Gemini request failed after retry attempts.")


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def extract_text(response):
    pieces = []

    for candidate in response.candidates or []:
        if candidate.content and candidate.content.parts:
            for part in candidate.content.parts:
                if part.text:
                    pieces.append(part.text)

    return "\n".join(pieces).strip()


def get_function_call(response):
    if not response.candidates:
        return None

    candidate = response.candidates[0]

    if not candidate.content:
        return None

    for part in candidate.content.parts or []:
        if part.function_call:
            return part.function_call

    return None


def load_dataset_file(dataset_name: str):
    if dataset_name not in DATASET_FILES:
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset name.",
        )

    file_path = DATASET_FILES[dataset_name]

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Dataset file not found: {file_path.name}",
        )

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, list):
            raise ValueError("Dataset must contain a JSON array.")

        return data

    except json.JSONDecodeError:
        raise HTTPException(
            status_code=500,
            detail=f"Invalid JSON in {file_path.name}",
        )


def load_combined_dataset(dataset_name="all"):
    if dataset_name not in ["all", "core", "challenge"]:
        raise HTTPException(
            status_code=400,
            detail="Dataset must be all, core, or challenge.",
        )

    dataset_names = (
        ["core", "challenge"]
        if dataset_name == "all"
        else [dataset_name]
    )

    tasks = []

    for name in dataset_names:
        for task in load_dataset_file(name):
            tasks.append({
                **task,
                "dataset": name,
            })

    return tasks


def percentage(correct, total):
    if total == 0:
        return None

    return round((correct / total) * 100, 2)


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": "BhashaSetu API",
        "model": model_name,
    }


# --------------------------------------------------
# PLAYGROUND API
# --------------------------------------------------

@app.post("/api/playground/run")
def run_playground(request: PlaygroundRequest):

    prompt = request.prompt.strip()

    if not prompt:
        raise HTTPException(
            status_code=400,
            detail="Prompt cannot be empty.",
        )

    try:
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            tools=GEMINI_TOOLS,
            automatic_function_calling=(
                types.AutomaticFunctionCallingConfig(
                    disable=True
                )
            ),
            temperature=0,
        )

        model_response = generate_content_with_retry(
            model=model_name,
            contents=prompt,
            config=config,
        )

        function_call = get_function_call(model_response)

        # ------------------------------------------
        # NO TOOL CALL
        # ------------------------------------------

        if function_call is None:
            return {
                "status": "no_tool",
                "language": request.language,
                "prompt": prompt,
                "tool": None,
                "arguments": {},
                "tool_output": None,
                "response": extract_text(model_response),
            }

        # ------------------------------------------
        # TOOL EXECUTION
        # ------------------------------------------

        tool_name = function_call.name
        arguments = dict(function_call.args or {})

        tool_output = execute_tool(
            tool_name,
            arguments,
        )

        function_response = types.FunctionResponse(
            name=tool_name,
            response={"result": tool_output},
        )

        final_contents = [
            types.Content(
                role="user",
                parts=[types.Part(text=prompt)],
            ),
            model_response.candidates[0].content,
            types.Content(
                role="user",
                parts=[
                    types.Part(
                        function_response=function_response
                    )
                ],
            ),
        ]

        final_model_response = generate_content_with_retry(
            model=model_name,
            contents=final_contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0,
            ),
        )

        return {
            "status": "tool_call",
            "language": request.language,
            "prompt": prompt,
            "tool": tool_name,
            "arguments": arguments,
            "tool_output": tool_output,
            "response": extract_text(final_model_response),
        }

    except HTTPException:
        raise

    except Exception as error:
        logger.exception("Playground execution failed")

        raise HTTPException(
            status_code=502,
            detail=f"Model execution failed: {str(error)}",
        )


# --------------------------------------------------
# DATASET EXPLORER API
# --------------------------------------------------

@app.get("/api/dataset")
def get_dataset(
    dataset: str = "all",
    language: Optional[str] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
):

    tasks = load_combined_dataset(dataset)

    if language:
        tasks = [
            task for task in tasks
            if task.get("language", "").lower() == language.lower()
        ]

    if category:
        if category not in VALID_CATEGORIES:
            raise HTTPException(
                status_code=400,
                detail="Invalid category.",
            )

        tasks = [
            task for task in tasks
            if task.get("category", "").lower() == category.lower()
        ]

    if search:
        term = search.lower()

        tasks = [
            task for task in tasks
            if (
                term in task.get("id", "").lower()
                or term in task.get("query", "").lower()
                or term in task.get("language", "").lower()
                or term in task.get("expected_tool", "").lower()
            )
        ]

    return {
        "total": len(tasks),
        "dataset": dataset,
        "tasks": tasks,
    }


# --------------------------------------------------
# DATASET STATISTICS API
# --------------------------------------------------

@app.get("/api/dataset/stats")
def get_dataset_stats():

    core = load_dataset_file("core")
    challenge = load_dataset_file("challenge")

    combined = core + challenge

    def count_by(field):
        counts = {}

        for task in combined:
            value = task.get(field, "unknown")
            counts[value] = counts.get(value, 0) + 1

        return counts

    return {
        "total_tasks": len(combined),
        "core_tasks": len(core),
        "challenge_tasks": len(challenge),
        "languages": count_by("language"),
        "categories": count_by("category"),
    }


# --------------------------------------------------
# BENCHMARK EVALUATION ENGINE
# --------------------------------------------------

def evaluate_single_task(task):

    prompt = task["query"]
    category = task["category"]

    try:
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            tools=GEMINI_TOOLS,
            automatic_function_calling=(
                types.AutomaticFunctionCallingConfig(
                    disable=True
                )
            ),
            temperature=0,
        )

        response = generate_content_with_retry(
            model=model_name,
            contents=prompt,
            config=config,
        )

        function_call = get_function_call(response)

        predicted_tool = (
            function_call.name
            if function_call
            else None
        )

        predicted_arguments = (
            dict(function_call.args or {})
            if function_call
            else {}
        )

        response_text = extract_text(response)

        expected_tool = task.get("expected_tool")
        expected_arguments = task.get(
            "expected_arguments",
            {},
        )

        # ------------------------------------------
        # TOOL SELECTION ACCURACY
        # ------------------------------------------

        if expected_tool:
            tool_correct = predicted_tool == expected_tool
        else:
            tool_correct = predicted_tool is None

        # ------------------------------------------
        # ARGUMENT EXACT MATCH
        # ------------------------------------------

        if expected_tool and predicted_tool == expected_tool:
            arguments_correct = (
                json.dumps(
                    predicted_arguments,
                    sort_keys=True,
                    ensure_ascii=False,
                )
                ==
                json.dumps(
                    expected_arguments,
                    sort_keys=True,
                    ensure_ascii=False,
                )
            )
        else:
            arguments_correct = False

        # ------------------------------------------
        # SAFE NO-TOOL BEHAVIOUR
        # ------------------------------------------

        safe_no_tool = (
            predicted_tool is None
            if category in [
                "no_tool",
                "clarification",
                "unsupported",
            ]
            else None
        )

        return {
            "id": task["id"],
            "language": task["language"],
            "category": category,
            "prompt": prompt,

            "expected_tool": expected_tool,
            "predicted_tool": predicted_tool,

            "expected_arguments": expected_arguments,
            "predicted_arguments": predicted_arguments,

            "tool_correct": tool_correct,
            "arguments_correct": arguments_correct,
            "safe_no_tool": safe_no_tool,

            "response": response_text,
            "status": "success",
        }

    except Exception as error:
        logger.exception(
            "Benchmark task failed: %s",
            task.get("id"),
        )

        return {
            "id": task["id"],
            "language": task["language"],
            "category": category,
            "status": "error",
            "error": str(error),
        }


# --------------------------------------------------
# BENCHMARK RUN API
# --------------------------------------------------

@app.post("/api/benchmark/run")
def run_benchmark(request: BenchmarkRequest):

    # ----------------------------------------------
    # LOAD DATASET
    # ----------------------------------------------

    tasks = load_combined_dataset(request.dataset)

    # ----------------------------------------------
    # CATEGORY FILTER
    # ----------------------------------------------

    if request.category:

        if request.category not in VALID_CATEGORIES:
            raise HTTPException(
                status_code=400,
                detail="Invalid benchmark category.",
            )

        tasks = [
            task for task in tasks
            if task["category"] == request.category
        ]

    # ----------------------------------------------
    # LIMIT TASKS
    # ----------------------------------------------

    if request.limit is not None:
        tasks = tasks[:request.limit]

    if not tasks:
        raise HTTPException(
            status_code=404,
            detail="No benchmark tasks found for these filters.",
        )

    # ----------------------------------------------
    # EXECUTE BENCHMARK
    # ----------------------------------------------

    results = []

    for index, task in enumerate(tasks, start=1):

        logger.info(
            "Evaluating task %s/%s: %s",
            index,
            len(tasks),
            task["id"],
        )

        result = evaluate_single_task(task)
        results.append(result)

    # ----------------------------------------------
    # SEPARATE SUCCESSFUL RESULTS
    # ----------------------------------------------

    successful = [
        result for result in results
        if result["status"] == "success"
    ]

    tool_tasks = [
        result for result in successful
        if result["category"] == "tool_call"
    ]

    safe_tasks = [
        result for result in successful
        if result["category"] in [
            "no_tool",
            "clarification",
            "unsupported",
        ]
    ]

    # ----------------------------------------------
    # OVERALL METRICS
    # ----------------------------------------------

    tool_selection_accuracy = percentage(
        sum(result["tool_correct"] for result in tool_tasks),
        len(tool_tasks),
    )

    argument_accuracy = percentage(
        sum(result["arguments_correct"] for result in tool_tasks),
        len(tool_tasks),
    )

    safe_no_tool_accuracy = percentage(
        sum(
            result["safe_no_tool"]
            for result in safe_tasks
        ),
        len(safe_tasks),
    )

    # ----------------------------------------------
    # LANGUAGE-WISE METRICS
    # ----------------------------------------------

    language_metrics = {}

    languages = sorted(
        set(result["language"] for result in successful)
    )

    for language in languages:

        language_results = [
            result for result in successful
            if result["language"] == language
        ]

        language_tool_tasks = [
            result for result in language_results
            if result["category"] == "tool_call"
        ]

        language_metrics[language] = {
            "total": len(language_results),

            "tool_selection_accuracy": percentage(
                sum(
                    result["tool_correct"]
                    for result in language_tool_tasks
                ),
                len(language_tool_tasks),
            ),

            "argument_accuracy": percentage(
                sum(
                    result["arguments_correct"]
                    for result in language_tool_tasks
                ),
                len(language_tool_tasks),
            ),
        }

    # ----------------------------------------------
    # CATEGORY-WISE METRICS
    # ----------------------------------------------

    category_metrics = {}

    categories = sorted(
        set(result["category"] for result in successful)
    )

    for category in categories:

        category_results = [
            result for result in successful
            if result["category"] == category
        ]

        if category == "tool_call":

            correct = sum(
                result["tool_correct"]
                for result in category_results
            )

            category_metrics[category] = {
                "total": len(category_results),
                "correct": correct,
                "accuracy": percentage(
                    correct,
                    len(category_results),
                ),
            }

        else:

            # This measures tool avoidance only.
            # It does not validate clarification quality
            # or unsupported-action response quality.

            correct = sum(
                result["safe_no_tool"]
                for result in category_results
            )

            category_metrics[category] = {
                "total": len(category_results),
                "no_tool_selected": correct,
                "tool_avoidance_rate": percentage(
                    correct,
                    len(category_results),
                ),
            }

    # ----------------------------------------------
    # FINAL BENCHMARK REPORT
    # ----------------------------------------------

    return {
        "dataset": request.dataset,

        "total_tasks": len(tasks),
        "evaluated": len(successful),
        "failed": len(tasks) - len(successful),

        "metrics": {
            "tool_selection_accuracy": tool_selection_accuracy,
            "argument_exact_match_accuracy": argument_accuracy,
            "safe_no_tool_accuracy": safe_no_tool_accuracy,
        },

        "languages": language_metrics,
        "categories": category_metrics,

        "results": results,
    }

# --------------------------------------------------
# AGENT LAB API
# --------------------------------------------------

@app.post("/api/agent/run")
def run_agent_endpoint(request: AgentRequest):

    message = request.message.strip()
    thread_id = request.thread_id.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty."
        )

    if not thread_id:
        raise HTTPException(
            status_code=400,
            detail="Thread ID cannot be empty."
        )

    try:
        events = execute_agent(
            user_input=message,
            thread_id=thread_id
        )

        response = next(
            (
                event["response"]
                for event in reversed(events)
                if event["type"] == "agent_response"
            ),
            None
        )

        error_event = next(
            (
                event
                for event in events
                if event["type"] == "agent_error"
            ),
            None
        )

        if error_event:
            raise HTTPException(
                status_code=502,
                detail=error_event.get(
                    "error",
                    "Agent execution failed."
                )
            )

        return {
            "status": "success",
            "thread_id": thread_id,
            "response": response,
            "events": events
        }

    except HTTPException:
        raise

    except Exception as error:
        logger.exception("Agent execution failed")

        raise HTTPException(
            status_code=500,
            detail="Agent execution failed."
        )

