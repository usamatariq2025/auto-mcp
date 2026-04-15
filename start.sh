#!/usr/bin/env bash
# =============================================================================
# AutoMCP - Start All Services (Linux/Mac)
# =============================================================================
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

echo -e "${CYAN}============================================================${NC}"
echo -e "${CYAN}  AutoMCP - Starting All Services${NC}"
echo -e "${CYAN}============================================================${NC}"

# --------------------------------------------------------------------------
# 1. Check prerequisites
# --------------------------------------------------------------------------
echo -e "\n${YELLOW}[1/4] Checking prerequisites...${NC}"

# Python
if ! command -v python3 &>/dev/null; then
    echo -e "${RED}ERROR: python3 not found. Install Python 3.10+.${NC}"
    exit 1
fi
PYTHON=python3
echo -e "  Python: $($PYTHON --version)"

# .env file
if [ ! -f .env ]; then
    if [ -f .env.example ]; then
        echo -e "  ${YELLOW}No .env found. Copying from .env.example...${NC}"
        cp .env.example .env
        echo -e "  ${YELLOW}Please edit .env and add your API keys, then re-run this script.${NC}"
        exit 1
    else
        echo -e "  ${RED}ERROR: No .env or .env.example found.${NC}"
        exit 1
    fi
fi
echo -e "  .env: found"

# --------------------------------------------------------------------------
# 2. Setup virtual environment
# --------------------------------------------------------------------------
echo -e "\n${YELLOW}[2/4] Setting up Python virtual environment...${NC}"

if [ ! -d .venv ]; then
    echo -e "  Creating virtual environment..."
    $PYTHON -m venv .venv
fi

source .venv/bin/activate
echo -e "  Virtual env activated: $(which python)"

# Install dependencies
echo -e "  Installing Python dependencies..."
pip install -q -r requirements.txt 2>&1 | tail -1

# --------------------------------------------------------------------------
# 3. Start backend agents
# --------------------------------------------------------------------------
echo -e "\n${YELLOW}[3/4] Starting backend agents...${NC}"

# Create a PID file directory
mkdir -p .pids

# Start the agent launcher (runs all 4 agents: orchestrator, generator, validator, ui_controller)
echo -e "  Starting Agent Launcher (Orchestrator, Generator, Validator, UI Controller)..."
$PYTHON launch_agents.py > logs/agents.log 2>&1 &
echo $! > .pids/agents.pid
echo -e "  ${GREEN}Agents PID: $(cat .pids/agents.pid)${NC}"

# Start the backend API server
echo -e "  Starting Backend API Server (port 8000)..."
$PYTHON -m uvicorn api_collector_backend.app:app --host 127.0.0.1 --port 8000 > logs/backend.log 2>&1 &
echo $! > .pids/backend.pid
echo -e "  ${GREEN}Backend PID: $(cat .pids/backend.pid)${NC}"

# --------------------------------------------------------------------------
# 4. Start frontend (if node is available)
# --------------------------------------------------------------------------
echo -e "\n${YELLOW}[4/4] Starting frontend...${NC}"

if [ -d api_collector_frontend ]; then
    cd api_collector_frontend
    if [ ! -d node_modules ]; then
        echo -e "  Installing frontend dependencies..."
        if command -v npm &>/dev/null; then
            npm install --silent 2>&1 | tail -1
        elif command -v npx &>/dev/null; then
            npx --yes npm install --silent 2>&1 | tail -1
        else
            echo -e "  ${YELLOW}WARNING: npm/npx not found. Skipping frontend.${NC}"
            cd "$SCRIPT_DIR"
            echo -e "\n${GREEN}============================================================${NC}"
            echo -e "${GREEN}  Backend services started (frontend skipped - install Node.js)${NC}"
            echo -e "${GREEN}============================================================${NC}"
            echo -e "\n  Services:"
            echo -e "    Backend API:     http://127.0.0.1:8000"
            echo -e "    Orchestrator:    http://127.0.0.1:8100"
            echo -e "    Generator:       http://127.0.0.1:8101"
            echo -e "    Validator:       http://127.0.0.1:8002"
            echo -e "    UI Controller:   http://127.0.0.1:8102"
            echo -e "\n  Stop: ./stop.sh"
            exit 0
        fi
    fi

    echo -e "  Starting Vite dev server (port 5173)..."
    if command -v npm &>/dev/null; then
        npm run dev > "$SCRIPT_DIR/logs/frontend.log" 2>&1 &
    else
        npx --yes npm run dev > "$SCRIPT_DIR/logs/frontend.log" 2>&1 &
    fi
    echo $! > "$SCRIPT_DIR/.pids/frontend.pid"
    echo -e "  ${GREEN}Frontend PID: $(cat "$SCRIPT_DIR/.pids/frontend.pid")${NC}"
    cd "$SCRIPT_DIR"
else
    echo -e "  ${YELLOW}WARNING: api_collector_frontend/ not found. Skipping frontend.${NC}"
fi

# --------------------------------------------------------------------------
# Done
# --------------------------------------------------------------------------
echo -e "\n${GREEN}============================================================${NC}"
echo -e "${GREEN}  All services started successfully!${NC}"
echo -e "${GREEN}============================================================${NC}"
echo -e "\n  Services:"
echo -e "    Frontend:        ${CYAN}http://127.0.0.1:5173${NC}"
echo -e "    Backend API:     http://127.0.0.1:8000"
echo -e "    Orchestrator:    http://127.0.0.1:8100"
echo -e "    Generator:       http://127.0.0.1:8101"
echo -e "    Validator:       http://127.0.0.1:8002"
echo -e "    UI Controller:   http://127.0.0.1:8102"
echo -e "\n  Logs:  ./logs/"
echo -e "  Stop:  ${CYAN}./stop.sh${NC}"
echo -e ""
