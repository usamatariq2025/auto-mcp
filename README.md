# AutoMCP - Automated MCP Server Generator

A multi-agent service that automatically generates, validates, and iteratively improves [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) server code from API specifications. An external agent or user provides API tools (OpenAPI spec, Postman collection, URL, SDK name, or raw tool definitions) and AutoMCP returns production-ready MCP server Python code -- no knowledge of the internal pipeline is needed.

---

## Table of Contents

1. [How It Works](#how-it-works)
2. [Architecture](#architecture)
3. [Prerequisites](#prerequisites)
4. [Installation](#installation)
5. [Configuration](#configuration)
6. [Running the System](#running-the-system)
7. [Service Integration (API Reference)](#service-integration-api-reference)
8. [Using the Web UI](#using-the-web-ui)
9. [Project Structure](#project-structure)
10. [Testing](#testing)
11. [Troubleshooting](#troubleshooting)

---

## How It Works

```
External Agent / User
        |
        |  POST /pipeline/start  (or /pipeline/auto-run)
        v
  +--------------+       +-----------+       +-----------+
  | Orchestrator | ----> | Generator | ----> | Validator |
  |  (port 8100) |       | (port 8101)|      | (port 8002)|
  +--------------+       +-----------+       +-----------+
        |                      |                    |
        |   iterate until      |   LLM-based code   |  syntax, static
        |   score >= 80        |   generation        |  analysis, MCP
        |   or max iterations  |   (OpenAI GPT-4o)   |  compliance, ruff
        |                      |                    |
        v                      v                    v
  Final MCP Server Code (.py)
```

1. **Input** -- Provide API tools in any supported format.
2. **Generation** -- The Generator Agent calls OpenAI to produce a FastMCP server.
3. **Validation** -- The Validator Agent runs syntax checks, static analysis, MCP compliance checks, ruff auto-fix, and optional LLM review.
4. **Iteration** -- If the quality score is below the threshold (default 80/100), the Orchestrator sends fix instructions back to the Generator for another attempt. This repeats up to `MAX_ITERATIONS` (default 5).
5. **Output** -- The approved MCP server code is returned.

---

## Architecture

The system is composed of **6 services** that communicate via HTTP (JSON-RPC 2.0 / A2A protocol) and WebSocket:

| Service | Default Port | Role |
|---|---|---|
| **Backend API** | 8000 | REST API for tool collection, file parsing, chat, MCP generation endpoint |
| **Orchestrator Agent** | 8100 | Pipeline master controller -- state machine, iteration logic, routing |
| **Generator Agent** | 8101 | LLM-based MCP code generation (OpenAI) |
| **Validator Agent** | 8002 | Multi-layer code validation and quality scoring |
| **UI Controller Agent** | 8102 | WebSocket bridge for real-time frontend updates |
| **Frontend** | 5173 | React/TypeScript web UI (Vite dev server) |

### Agent Communication

Agents use the **A2A (Agent-to-Agent) protocol**, a JSON-RPC 2.0 based messaging format. Each agent exposes a `POST /a2a` endpoint. The Orchestrator coordinates the flow:

```
Orchestrator --[tasks/send]--> Generator --[code]--> Orchestrator
Orchestrator --[tasks/send]--> Validator --[validation result]--> Orchestrator
Orchestrator --[telemetry]--> UI Controller --[WebSocket]--> Frontend
```

### Validation Pipeline (4 layers)

1. **Ruff Auto-Fix** -- Automatically fixes formatting, unused imports, style issues.
2. **Syntax Validation** -- `ast.parse()` check to ensure code is valid Python.
3. **Static Analysis** -- Checks for undefined names, missing imports, dangerous patterns.
4. **MCP Compliance** -- Verifies FastMCP import, server instance, tool decorators, docstrings, `if __name__ == "__main__"` guard.
5. **LLM Review** (optional, advisory) -- GPT-based code review for quality suggestions.

### Scoring

- Score starts at 100, deductions applied per category (syntax, runtime, MCP compliance, etc.).
- Each category has a max deduction cap to allow recovery across iterations.
- `MIN_SCORE = 10` -- even worst code gets a non-zero score to enable learning gradient.
- `APPROVAL_THRESHOLD = 80` -- code with score >= 80 is approved.

---

## Prerequisites

- **Python 3.10+** (3.11+ recommended)
- **Node.js 18+** (for the frontend web UI; optional if using API-only)
- **npm** (comes with Node.js)
- **OpenAI API Key** (required for LLM-based generation and validation)
- **Google API Key** (optional, for Gemini-based ADK generation via `mcp-generator/`)

---

## Installation

### 1. Clone / download the project

```bash
cd /path/to/IAE-AutoMCP-MCPValidatorFinal
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv .venv

# Linux/Mac:
source .venv/bin/activate

# Windows:
.venv\Scripts\activate
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and set at minimum:

```
OPENAI_API_KEY=sk-your-openai-key-here
```

See [Configuration](#configuration) for all options.

### 5. Install frontend dependencies (optional)

```bash
cd api_collector_frontend
npm install
cd ..
```

---

## Configuration

All configuration is done via environment variables in the `.env` file. See `.env.example` for the full template.

### Required

| Variable | Description |
|---|---|
| `OPENAI_API_KEY` | API key for code generation and validation (OpenAI or compatible provider) |

### Using OpenAI-Compatible Providers

AutoMCP works with **any OpenAI-compatible API** -- not just OpenAI. Set `OPENAI_BASE_URL` to point at your provider:

```bash
# Ollama (local)
OPENAI_BASE_URL=http://localhost:11434/v1
OPENAI_API_KEY=ollama                    # Ollama ignores the key but it must be set
OPENAI_MODEL=llama3

# LM Studio (local)
OPENAI_BASE_URL=http://localhost:1234/v1
OPENAI_API_KEY=lm-studio
OPENAI_MODEL=deepseek-coder

# vLLM (local)
OPENAI_BASE_URL=http://localhost:8080/v1
OPENAI_API_KEY=token-abc123
OPENAI_MODEL=codellama

# Together AI
OPENAI_BASE_URL=https://api.together.xyz/v1
OPENAI_API_KEY=your-together-key
OPENAI_MODEL=meta-llama/Llama-3-70b-chat-hf

# Groq
OPENAI_BASE_URL=https://api.groq.com/openai/v1
OPENAI_API_KEY=your-groq-key
OPENAI_MODEL=llama3-70b-8192
```

### Optional

| Variable | Default | Description |
|---|---|---|
| `OPENAI_BASE_URL` | (none, uses OpenAI) | Base URL for any OpenAI-compatible API |
| `GOOGLE_API_KEY` | (none) | Google API key for Gemini ADK generation |
| `OPENAI_MODEL` | `gpt-4o` | Model name (must match your provider) |
| `GEMINI_MODEL` | `gemini-2.5-flash-lite` | Gemini model for ADK generation |
| `BACKEND_PORT` | `8000` | Backend API server port |
| `VALIDATOR_PORT` | `8002` | Validator Agent port |
| `ORCHESTRATOR_PORT` | `8100` | Orchestrator Agent port |
| `GENERATOR_PORT` | `8101` | Generator Agent port |
| `UI_CONTROLLER_PORT` | `8102` | UI Controller Agent port |
| `HTTP_TIMEOUT` | `30.0` | HTTP request timeout (seconds) |
| `LLM_TIMEOUT` | `120.0` | LLM call timeout (seconds) |
| `MAX_ITERATIONS` | `5` | Max generate-validate cycles |
| `MIN_SCORE` | `10` | Minimum validation score (never 0) |
| `APPROVAL_THRESHOLD` | `80` | Score needed for approval |
| `MAX_CODE_SIZE` | `1000000` | Max code size in bytes (DoS prevention) |
| `MAX_LINES` | `10000` | Max lines of code (DoS prevention) |

---

## Running the System

### Option A: Linux/Mac scripts

```bash
# Start everything
./start.sh

# Stop everything
./stop.sh
```

### Option B: Windows batch file

```cmd
START_EVERYTHING.bat
```

### Option C: Manual start (recommended for development/debugging)

Open **5 separate terminals**, all from the project root with the virtual environment activated:

```bash
# Terminal 1 -- Backend API
python -m uvicorn api_collector_backend.app:app --host 127.0.0.1 --port 8000

# Terminal 2 -- All Agents (Orchestrator + Generator + Validator + UI Controller)
python launch_agents.py

# Terminal 3 -- Frontend (optional)
cd api_collector_frontend
npm run dev
```

Or start agents individually:

```bash
# Terminal 2a -- Orchestrator
python -m agents.orchestrator.orchestrator_agent

# Terminal 2b -- Generator
python -m agents.generator.generator_agent

# Terminal 2c -- Validator
python -m agents.validator.validator_agent

# Terminal 2d -- UI Controller
python -m agents.ui_controller.ui_controller_agent
```

### Verify services are running

```bash
curl http://127.0.0.1:8000/health    # Backend
curl http://127.0.0.1:8100/health    # Orchestrator (returns 404 if no /health, but 8100 is alive)
curl http://127.0.0.1:8101/health    # Generator
curl http://127.0.0.1:8002/health    # Validator
curl http://127.0.0.1:8102/health    # UI Controller
```

---

## Service Integration (API Reference)

This is the section for external agents or services that want to call AutoMCP programmatically without knowing internal details.

### Quick Start: Generate MCP Server from Tools JSON

The simplest integration path -- POST your tools to the Orchestrator and poll for results:

```bash
# 1. Start pipeline with pre-defined tools
curl -X POST http://127.0.0.1:8100/pipeline/start \
  -H "Content-Type: application/json" \
  -d '{
    "source_type": "default",
    "tools": [
      {
        "name": "get_users",
        "description": "Fetch all users",
        "method": "GET",
        "path": "/users",
        "parameters": []
      },
      {
        "name": "get_user_by_id",
        "description": "Fetch a single user by ID",
        "method": "GET",
        "path": "/users/{id}",
        "parameters": [
          {"name": "id", "type": "integer", "required": true, "description": "User ID"}
        ]
      }
    ]
  }'

# Response: {"success": true, "context_id": "ctx-1713190800.123"}
```

```bash
# 2. Poll pipeline status
curl http://127.0.0.1:8100/pipeline/{context_id}/status

# Response shows: state, iteration, quality_score, approved, errors
```

```bash
# 3. Retrieve generated code (when state is "done")
curl http://127.0.0.1:8100/pipeline/{context_id}/code

# Response: {"code": "from fastmcp import FastMCP\n...", "iteration": 3, ...}
```

### Auto Run: Fully Automated Pipeline

For a completely hands-off experience, use the auto-run endpoint:

```bash
curl -X POST http://127.0.0.1:8100/pipeline/auto-run \
  -H "Content-Type: application/json" \
  -d '{
    "source_type": "default",
    "tools": [ ... ],
    "iterations": 5,
    "auto_validate": true,
    "auto_regenerate": true
  }'

# Response: {"success": true, "context_id": "ctx-...", "auto_run": true}
```

```bash
# Poll auto-run status
curl http://127.0.0.1:8100/pipeline/{context_id}/auto-run/status

# Stop auto-run early
curl -X POST http://127.0.0.1:8100/pipeline/{context_id}/auto-run/stop
```

### Generate from URL or File (via Backend)

If you have an OpenAPI spec URL or a Postman collection file:

```bash
# From URL -- collects tools automatically then generates MCP server
curl -X POST http://127.0.0.1:8000/create-mcp-server \
  -F "url=https://petstore.swagger.io/v2/swagger.json" \
  -F "source_type=openapi"

# Response: {"success": true, "job_id": "uuid-...", "tools_count": 20}

# Poll job status
curl http://127.0.0.1:8000/job-status/{job_id}
```

```bash
# From file upload
curl -X POST http://127.0.0.1:8000/create-mcp-server \
  -F "file=@my_openapi_spec.json" \
  -F "source_type=openapi"
```

### Collect Tools Only (without generation)

```bash
# Extract tools from a Postman collection
curl -X POST http://127.0.0.1:8000/collect-tools \
  -F "file=@postman_collection.json" \
  -F "source_type=postman"

# Extract tools from a URL
curl -X POST http://127.0.0.1:8000/collect-tools \
  -F "url=https://api.example.com/docs" \
  -F "source_type=url"

# Extract tools from a Python SDK
curl -X POST http://127.0.0.1:8000/collect-tools \
  -F "sdk_name=stripe" \
  -F "source_type=sdk"
```

### Generate Code Directly (Backend Endpoint)

This endpoint uses Gemini ADK (if available) or falls back to deterministic generation:

```bash
curl -X POST http://127.0.0.1:8000/generate-mcp-code \
  -H "Content-Type: application/json" \
  -d '{
    "tools": [...],
    "iteration": 1,
    "use_validator": true
  }'
```

### Chat with Tools

Interactive chat that can execute tool calls:

```bash
curl -X POST http://127.0.0.1:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Get all users",
    "tools": [
      {
        "name": "get_users",
        "description": "Fetch all users",
        "method": "GET",
        "path": "/users",
        "base_url": "https://jsonplaceholder.typicode.com",
        "parameters": []
      }
    ]
  }'
```

### Submit Pre-Generated Draft for Validation

If you have code from another generator and want AutoMCP to validate it:

```bash
curl -X POST http://127.0.0.1:8100/draft/submit \
  -H "Content-Type: application/json" \
  -d '{
    "context_id": "my-context-1",
    "generated_output": "from fastmcp import FastMCP\n...",
    "tools_used": [{"name": "get_users"}]
  }'
```

### WebSocket Real-Time Updates

Connect to the UI Controller for live pipeline updates:

```javascript
const ws = new WebSocket("ws://127.0.0.1:8102/ws");

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  // data.type: "state_change" | "code_generated" | "validation_result" |
  //            "timer_tick" | "telemetry" | "auto_run_started" | ...
  console.log(data);
};

// Trigger actions from client
ws.send(JSON.stringify({ type: "validate_manual", context_id: "ctx-..." }));
ws.send(JSON.stringify({ type: "regenerate_manual", context_id: "ctx-..." }));
ws.send(JSON.stringify({
  type: "auto_run_start",
  tools: [...],
  iterations: 5
}));
```

### Complete API Endpoint Reference

#### Backend API (port 8000)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/collect-tools` | Extract tools from file/URL/SDK |
| `POST` | `/collect-tools/download` | Same as above, returns downloadable file |
| `POST` | `/create-mcp-server` | Collect tools + generate MCP server (background job) |
| `GET` | `/job-status/{job_id}` | Poll background job status |
| `GET` | `/jobs` | List all active jobs |
| `POST` | `/generate-mcp-code` | Generate code directly (ADK or deterministic) |
| `POST` | `/api/chat` | Chat with tools (OpenAI function calling) |
| `POST` | `/api/draft/generate` | System A: generate draft without validation |
| `GET` | `/health` | Health check |
| `GET` | `/ready` | Ready check |
| `WS` | `/ws/progress` | WebSocket for progress streaming |

#### Orchestrator Agent (port 8100)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/pipeline/start` | Start a new pipeline |
| `POST` | `/pipeline/auto-run` | Start automated pipeline (generate+validate+regen loop) |
| `GET` | `/pipeline/{ctx}/status` | Get pipeline status |
| `GET` | `/pipeline/{ctx}/code` | Get generated code |
| `POST` | `/pipeline/{ctx}/validate` | Manually trigger validation |
| `POST` | `/pipeline/{ctx}/regenerate` | Manually trigger regeneration |
| `GET` | `/pipeline/{ctx}/auto-run/status` | Get auto-run status |
| `POST` | `/pipeline/{ctx}/auto-run/stop` | Stop auto-run |
| `POST` | `/draft/submit` | Submit pre-generated code for validation |
| `POST` | `/a2a` | A2A protocol endpoint |
| `WS` | `/ws` | WebSocket for real-time updates |

#### Generator Agent (port 8101)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/a2a` | A2A protocol (code generation requests) |
| `GET` | `/health` | Health check |

#### Validator Agent (port 8002)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/a2a` | A2A protocol (validation requests) |
| `GET` | `/health` | Health check |

#### UI Controller Agent (port 8102)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/telemetry` | Ingest telemetry from agents |
| `POST` | `/broadcast` | Broadcast update to all WebSocket clients |
| `GET` | `/health` | Health check |
| `GET` | `/connections` | List active WebSocket connections |
| `WS` | `/ws` | WebSocket for frontend clients |

---

## Using the Web UI

1. Start all services (see [Running the System](#running-the-system)).
2. Open **http://127.0.0.1:5173** in your browser.
3. Choose an input method:
   - Upload an OpenAPI/Swagger JSON file
   - Upload a Postman collection
   - Paste an API documentation URL
   - Upload a `tools.json` file
   - Manually define tools
4. Click **"Generate MCP Server"** to start the pipeline.
5. Watch real-time progress: tool extraction, code generation, validation, scoring.
6. If the score is below 80, the system automatically regenerates with fix instructions.
7. Click **"Auto Run"** to fully automate the generate-validate-regen loop.
8. Download the final approved MCP server code.

---

## Project Structure

```
IAE-AutoMCP-MCPValidatorFinal/
|
|-- agents/                          # Agent implementations
|   |-- base_agent.py                # Abstract base class for all agents
|   |-- orchestrator/
|   |   |-- orchestrator_agent.py    # Pipeline master controller
|   |   |-- state_machine.py         # State machine with transitions & timers
|   |-- generator/
|   |   |-- generator_agent.py       # LLM-based code generation (OpenAI)
|   |-- validator/
|   |   |-- validator_agent.py       # Multi-layer validation orchestration
|   |   |-- syntax_validator.py      # ast.parse() syntax checking
|   |   |-- static_analysis.py       # Undefined names, missing imports, etc.
|   |   |-- mcp_compliance.py        # FastMCP protocol compliance checks
|   |   |-- scoring_engine.py        # Weighted quality scoring (0-100)
|   |   |-- ruff_integration.py      # Ruff auto-fix integration
|   |   |-- regression_checker.py    # Cross-iteration regression detection
|   |   |-- llm_validator.py         # Optional LLM-based advisory review
|   |-- ui_controller/
|       |-- ui_controller_agent.py   # WebSocket bridge to frontend
|
|-- api_collector_backend/           # Backend REST API (FastAPI)
|   |-- app.py                       # Main FastAPI app + endpoints
|   |-- chat_endpoint.py             # Chat with tools (OpenAI function calling)
|   |-- mcp_generator_endpoint.py    # Direct code generation endpoint
|   |-- system_a_routes.py           # System A draft generation routes
|   |-- models.py                    # Pydantic request/response models
|   |-- core/
|   |   |-- collector.py             # API tool collection logic
|   |-- parsers/
|   |   |-- openapi_parser.py        # OpenAPI/Swagger parser
|   |   |-- postman_parser.py        # Postman collection parser
|   |   |-- sdk_parser.py            # Python SDK introspection
|   |   |-- url_parser.py            # URL documentation scraper
|   |   |-- tools_json_parser.py     # Raw tools JSON parser
|   |-- utils/
|       |-- csv_export.py            # CSV export utility
|       |-- filetype_detection.py    # File type detection
|
|-- api_collector_frontend/          # React/TypeScript frontend (Vite)
|   |-- src/
|   |   |-- components/              # UI components
|   |   |-- hooks/                   # React hooks (usePipeline, useWebSocket)
|   |   |-- api/                     # Backend API client
|   |-- package.json
|   |-- vite.config.ts               # Dev server on port 5173
|
|-- shared/                          # Shared utilities
|   |-- a2a_protocol.py              # A2A JSON-RPC 2.0 message protocol
|   |-- message_types.py             # All Pydantic models (Pipeline, Validation, etc.)
|   |-- config.py                    # Centralized configuration from .env
|   |-- constants.py                 # Score thresholds, error codes, limits
|   |-- mcp_deterministic_generator.py  # Template-based fallback generator (no LLM)
|   |-- sample_queries.py            # Sample query generator for testing
|
|-- mcp-generator/                   # Standalone ADK-based generator (Gemini)
|   |-- agent_mcp_generator.py       # Google ADK agent for MCP generation
|   |-- prompt_manager.py            # Prompt templates for ADK agent
|   |-- examples/                    # Example MCP client/server
|   |-- documentation/               # ADK generation docs
|
|-- launch_agents.py                 # Start all 4 agents in one process
|-- start.sh                         # Linux/Mac launcher script
|-- stop.sh                          # Linux/Mac stop script
|-- START_EVERYTHING.bat             # Windows launcher script
|-- requirements.txt                 # Python dependencies
|-- .env.example                     # Environment variable template
|-- tests/                           # Unit tests
```

---

## Testing

### Run all tests

```bash
pytest tests/ -v
```

### Run specific test modules

```bash
# Scoring engine
pytest tests/test_scoring_engine.py -v

# A2A protocol
pytest tests/test_a2a_protocol.py -v

# Deterministic generator
pytest tests/test_deterministic_generator.py -v

# Config validation
pytest tests/test_config.py -v
```

---

## Troubleshooting

### "OPENAI_API_KEY not found"

Ensure `.env` exists in the project root and contains:
```
OPENAI_API_KEY=sk-your-key-here
```

### "Port already in use"

```bash
# Find and kill the process
lsof -ti:8000 | xargs kill -9    # Linux/Mac
netstat -ano | findstr :8000      # Windows (then taskkill /PID <PID> /F)
```

### "Ruff not found"

```bash
pip install ruff
```

### "Frontend won't start"

```bash
cd api_collector_frontend
rm -rf node_modules
npm install
npm run dev
```

### "Agents not communicating"

Check each health endpoint individually:
```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8002/health
curl http://127.0.0.1:8101/health
curl http://127.0.0.1:8102/health
```

### "google.genai import error"

This only affects the ADK-based generator (`mcp-generator/`). The main pipeline (Orchestrator + Generator + Validator) uses OpenAI and works independently. To fix:
```bash
pip install google-genai google-adk
```

### "Score always low / code not improving"

- Check that `OPENAI_API_KEY` is valid and has sufficient quota.
- Try `OPENAI_MODEL=gpt-4o` (higher quality than `gpt-4o-mini`).
- Increase `MAX_ITERATIONS` in `.env` to give more regeneration attempts.

---

## License

MIT License. See [LICENSE](LICENSE) for details.
