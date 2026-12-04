  # BhashaSetu

<p align="center">
  <strong>Bridging Languages. Benchmarking Intelligence.</strong>
</p>

<p align="center">
  A multilingual research platform for evaluating tool-calling reliability and exploring contextual, tool-using LLM agents across English, Hindi, and Hinglish.
</p>

<p align="center">
  <a href="https://bhasha-setu-eight.vercel.app/">Live Demo</a> ·
  <a href="https://bhashasetu-x.onrender.com/docs">API Documentation</a> ·
  <a href="https://github.com/Dibyasha2305/BhashaSetu">GitHub Repository</a>
</p>

---

## Overview

Large Language Models are increasingly capable of understanding multiple languages, but multilingual understanding does not automatically translate into reliable tool execution.

An agent must correctly interpret a user's intent, select the appropriate tool, generate valid arguments, execute the operation, and communicate the result accurately.

**BhashaSetu** explores this problem through a multilingual tool-calling benchmark and an interactive agent environment.

The platform currently focuses on three language settings:

- **English**
- **Hindi**
- **Hinglish**

It combines a benchmark-oriented evaluation pipeline with a separate LangGraph-powered Agent Lab to explore multilingual tool execution, multi-turn conversations, and contextual memory.

## Live Application

**Try BhashaSetu:** https://bhasha-setu-eight.vercel.app/

**Backend API:** https://bhashasetu-x.onrender.com

**API Documentation:** https://bhashasetu-x.onrender.com/docs

---

## Key Features

### 1. Multilingual Playground

Experiment with tool-calling requests in English, Hindi, and Hinglish.

- Submit natural-language instructions.
- Observe model-generated tool calls.
- Inspect selected tools and arguments.
- Examine execution results.

### 2. Benchmark Studio

Evaluate multilingual tool-calling behaviour through a structured benchmark pipeline.

The benchmark focuses on:

- Tool selection
- Argument generation
- Execution correctness
- Response quality

### 3. Dataset Explorer

Explore the benchmark dataset and inspect its statistics.

- Dataset records
- Task distribution
- Language-oriented exploration
- Dataset statistics

### 4. Model Arena

An interface for exploring and comparing model behaviour on multilingual tool-calling tasks.

### 5. Analytics

A consolidated view of benchmark-related evaluation results and performance metrics.

### 6. Agent Lab

A separate LangGraph-powered environment for experimenting with multilingual, tool-using agents.

**Current capabilities:**

- Multi-turn conversations
- Contextual memory through LangGraph checkpointers
- Tool execution using registered tools
- Structured execution events
- Hindi, English, and Hinglish interactions
- Agent responses grounded in tool results

The Agent Lab currently uses mock order-management tools:

| Tool | Purpose |
|---|---|
| `check_order_status` | Retrieve an order's status |
| `get_customer_recent_orders` | Retrieve recent orders |
| `track_order_delivery` | Retrieve delivery information |

The agent can interpret requests such as:

- "Track my order ORD101."
- "मेरा ऑर्डर ORD102 कहाँ है?"
- "Mera order ORD103 kab tak aayega?"

It can also handle follow-up questions using the conversation's context.

---

## Architecture

BhashaSetu uses a React frontend, a FastAPI backend, and separate execution pipelines for benchmarking and agent interactions.

```text
                 USER
                   |
                   v
          REACT + VITE FRONTEND
                   |
                   v
              FASTAPI
                   |
          +--------+--------+
          |                 |
          v                 v
    BENCHMARK PIPELINE   AGENT LAB
          |                 |
          v                 v
      GEMINI API        LANGGRAPH
          |                 |
          v                 v
    TOOL REGISTRY      AGENT WORKFLOW
          |                 |
          v                 v
    TOOL EXECUTION      LANGCHAIN TOOLS
          |                 |
          v                 v
    EVALUATION          MOCK ORDER TOOLS
          |                 |
          v                 v
       RESULTS        EXECUTION EVENTS
```

The benchmark pipeline and Agent Lab are intentionally separate. Agent Lab does not replace the existing benchmark execution workflow.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, Vite, CSS |
| Backend | Python, FastAPI |
| LLM Integration | Google Gemini |
| Agent Framework | LangChain, LangGraph |
| Tool Integration | LangChain Tool Calling |
| Conversation Memory | LangGraph InMemorySaver |
| Deployment | Vercel, Render |

---

## Agent Lab: Evaluation

Agent Lab includes a separate evaluation suite containing **12 test cases** across English, Hindi, Hinglish, multi-turn memory, and ambiguous requests.

### Evaluation dimensions

| Metric | What it evaluates |
|---|---|
| Tool Selection Accuracy | Whether the agent selects the expected tool |
| Tool Argument Accuracy | Whether the expected arguments are generated |
| Content Accuracy | Whether the response contains expected information |
| Language Consistency | Whether the response follows the expected language |
| Ambiguity Handling | Whether ambiguous requests are handled appropriately |

### Current evaluation results

| Metric | Result |
|---|---:|
| Total Test Cases | 12 |
| Passed | 12 |
| Failed | 0 |
| Tool Selection Accuracy | 100% |
| Tool Argument Accuracy | 100% |
| Content Accuracy | 100% |
| Language Consistency | 100% |

**Evaluation result: 12/12 passed.**

These results represent the current 12-case evaluation suite, not a claim of universal multilingual reliability.

---

## API Reference

The FastAPI backend exposes the following endpoints:

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Backend health check |
| POST | `/api/playground/run` | Execute playground requests |
| GET | `/api/dataset` | Retrieve dataset records |
| GET | `/api/dataset/stats` | Retrieve dataset statistics |
| POST | `/api/benchmark/run` | Execute benchmark evaluation |
| POST | `/api/agent/run` | Execute Agent Lab conversations |

Interactive API documentation:

https://bhashasetu-x.onrender.com/docs

---

## Local Setup

### Prerequisites

- Python 3.10+
- Node.js and npm
- Google Gemini API key

### 1. Clone the repository

```bash
git clone https://github.com/Dibyasha2305/BhashaSetu.git
cd BhashaSetu
```

### 2. Configure the backend

Create and activate a virtual environment:

```bash
python -m venv venv
```

Windows:

```powershell
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Never commit your `.env` file or expose your API key.

Start the backend:

```bash
uvicorn main:app --reload
```

Backend:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### 3. Configure the frontend

Open another terminal:

```bash
cd frontend
npm install
```

Create a `.env` file inside the frontend directory:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Start the frontend:

```bash
npm run dev
```

The application will be available at the local Vite development URL shown in the terminal.

---

## Project Structure

```text
BhashaSetu/
│
├── agent/
│   ├── model.py
│   ├── tools.py
│   ├── graph.py
│   ├── events.py
│   ├── runner.py
│   ├── evaluation_cases.py
│   ├── evaluator.py
│   └── test_memory.py
│
├── tools/
│   ├── mock_tools.py
│   ├── tool_registry.py
│   └── tool_schemas.py
│
├── evaluator/
│   └── evaluate.py
│
├── data/
│   └── tasks.json
│
├── reports/
│
├── frontend/
│   └── src/
│       ├── App.jsx
│       └── index.css
│
├── main.py
├── requirements.txt
├── .env.example
└── README.md
```

*The structure above highlights the principal project components.*

---

## Current Limitations

BhashaSetu is an evolving research project. Some current limitations include:

- Agent Lab uses mock order-management tools rather than live external services.
- Conversation memory uses an in-process LangGraph checkpointer. Sessions reset when the backend process restarts.
- Execution events are returned after the workflow completes; real-time streaming is not implemented.
- The Agent Lab evaluation suite currently contains 12 test cases.
- Content accuracy uses expected-keyword matching.
- Language consistency uses a lightweight heuristic rather than a dedicated language-identification model.

These limitations define potential areas for further experimentation.

## Future Scope

Potential directions for extending BhashaSetu include:

- Expanding multilingual datasets and evaluation scenarios.
- Testing additional LLMs and comparing their tool-calling reliability.
- Introducing persistent conversation memory.
- Implementing real-time execution streaming.
- Integrating external tools and APIs.
- Exploring more robust semantic evaluation metrics.
- Extending the benchmark to additional Indian languages.

---

## Motivation

Multilingual AI systems should do more than understand what users say. They should be able to act on those instructions reliably, regardless of the language in which they are expressed.

BhashaSetu is an exploration of that idea: evaluating the gap between multilingual understanding and reliable execution.

---

## Author

**Dibyasha**

B.Tech Computer Science and Engineering (AIML)

GitHub: [@Dibyasha2305](https://github.com/Dibyasha2305)

---

<p align="center">
  <strong>BhashaSetu — Bridging Languages. Benchmarking Intelligence.</strong>
</p>
