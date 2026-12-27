# Multi-Agent MCP Framework

A multi-agent AI system built with **FastAPI**, **React**, **Gemini** and the **Model Context Protocol (MCP)**. A planner splits a request into steps with dependencies, specialised agents run them, and progress is streamed live to a dashboard.

## Features

- **Agents:** Planner, Research, Coding, Math, Reviewer.
- **Orchestration:** Pydantic-validated plans; independent steps run in parallel; a step receives the outputs it depends on; a failed step skips only its dependents.
- **MCP tools** (official Python SDK, stdio): calculator, current_time, search (Wikipedia), memory_store, memory_search.
- **Streaming:** Server-Sent Events from `POST /execute/stream`, with a Stop button (steps not yet started are skipped).
- **Memory:** per-session history in SQLite; user messages and the latest answer are kept whole, older answers are cut to 200 characters (no extra LLM calls).

## Architecture

```
React ──POST /execute/stream──► FastAPI ──► Orchestrator ──► Planner (Gemini)
  ▲                                              │
  └────────────── SSE events ──────────── Task executor (dependency order)
                                             │             │
                                          Agents     MCP client ◄─stdio─► MCP server
```

Code lives in `backend/` (`agents`, `orchestrator`, `mcp_layer`, `memory`, `benchmarks`, `tests`) and `frontend/src/`.

## Setup (Windows PowerShell, from the project root)

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
# create backend\.env containing GOOGLE_API_KEY=...
cd backend
python check_api_key.py
python -m uvicorn app:app --reload
```

Second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Set `$env:GEMINI_MODEL` to override the default model (`gemini-3.6-flash`).

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/`, `/health` | Status |
| POST | `/chat`, `/plan` | Research agent only; plan only |
| POST | `/execute`, `/execute/stream` | Run a workflow (JSON or SSE) |
| GET | `/agents`, `/tools`, `/mcp/status` | Discovery |
| GET, DELETE | `/memory` | Session records (`X-Session-ID` header) |

## Tests and benchmarks (run in `backend`)

```powershell
python -m unittest tests.test_core tests.test_sse tests.test_memory -v
python -m benchmarks.tools_benchmark
python -m benchmarks.routing_benchmark --baseline-ref <commit with the original planner>
python -m benchmarks.token_benchmark
```

Tests use fake LLM agents. Routing and token benchmarks call Gemini. They resume from `benchmarks/results/`; delete the matching files to start a fresh run.

## Results (gemini-3.5-flash-lite, single trial)

**Routing**, 30 labelled tasks, exact agent sequence:

| | Original planner | Current planner |
|---|---:|---:|
| Routing accuracy | 96.7% (29/30) | 100% (30/30) |
| Held-out 10 tasks | 100% | 100% |
| Multi-step tasks with dependencies declared | 0% | 100% |

The routing difference is one task (an invalid JSON plan) and is within run-to-run variation. The original planner had no dependency field, so the last row reflects a new capability. The planner prompt was adjusted after seeing errors on the first 20 tasks, hence the held-out set.

**Inter-agent handoff**, 30 dependent tasks with random private data given only to the first agent (`python -m benchmarks.handoff_benchmark validate`, then `full`). Original code is run from git commit `2af0c4c`.

| Current system | Delivery | Completion |
|---|---:|---:|
| A: calculate from private numbers | 10/10 | 7/10 |
| B: select from private records | 10/10 | 9/10 |
| C: reuse a generated name | 10/10 | 10/10 |
| **All** | **30/30** | **26/30** |

The original system scored 0/30 on both, as expected: it never passed outputs between agents, so no relative improvement can be computed. Completion requires an exact final answer. The three A failures are model arithmetic errors. In B, task 18 is ambiguously worded ("release 3" against `release=8192`) and is still counted as a failure. Single run.

**Tokens**, two 8-turn conversations, provider-reported, including summarisation calls:

| | Full history | Window + summary |
|---|---:|---:|
| Total tokens | 23,230 | 23,433 (+0.9%) |
| Input tokens | 20,476 | 19,589 (-4.3%) |
| LLM calls | 31 | 41 |
| Correct answers | 15/16 | 14/16 |

Window + summary gave no net saving at this conversation length, so it is not the default.

The default method, **trimming older answers**, was then tested on two new 8-turn conversations (`python -m benchmarks.trim_benchmark`):

| | Full history | Trimmed history |
|---|---:|---:|
| Total tokens | 20,836 | 16,808 (-19.3%) |
| Input tokens | 18,846 | 14,563 (-22.7%) |
| LLM calls | 32 | 32 |
| Correct answers | 16/16 | 16/16 |

This is a single run. Correctness is a keyword check, and details beyond the first 200 characters of older answers are not kept.

**Tools:** 12/12 invocations succeeded through the task executor and MCP server (the one LLM step after search was replaced by an echo agent).

## Limitations

- A Gemini call already in progress cannot be cancelled.
- Dashboard execution records are in memory and reset on restart; conversation history persists.
- No authentication; the session ID is supplied by the client.

## Author

**Disham Rajak**, IIT Bombay · https://github.com/rajakdisham-code
