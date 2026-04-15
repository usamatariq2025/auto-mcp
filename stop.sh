#!/usr/bin/env bash
# =============================================================================
# AutoMCP - Stop All Services (Linux/Mac)
# =============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${YELLOW}Stopping AutoMCP services...${NC}"

# Kill by PID files
if [ -d .pids ]; then
    for pidfile in .pids/*.pid; do
        if [ -f "$pidfile" ]; then
            pid=$(cat "$pidfile")
            name=$(basename "$pidfile" .pid)
            if kill -0 "$pid" 2>/dev/null; then
                kill "$pid" 2>/dev/null
                echo -e "  Stopped ${name} (PID ${pid})"
            else
                echo -e "  ${YELLOW}${name} (PID ${pid}) already stopped${NC}"
            fi
            rm -f "$pidfile"
        fi
    done
fi

# Also kill any remaining processes by pattern
pkill -f "python.*launch_agents" 2>/dev/null && echo "  Killed launch_agents" || true
pkill -f "uvicorn.*api_collector_backend" 2>/dev/null && echo "  Killed backend" || true
pkill -f "python.*agents\." 2>/dev/null && echo "  Killed agent processes" || true
pkill -f "vite.*api_collector_frontend" 2>/dev/null && echo "  Killed frontend" || true

echo -e "${GREEN}All services stopped.${NC}"
