#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${APOLLO_DEMO_PORT:-8070}"
PID_FILE="/tmp/openwatt-local-apollo.pid"
LOG_FILE="/tmp/openwatt-local-apollo.log"

MODE="mock"
ACTION="start"

while [ $# -gt 0 ]; do
  case "$1" in
    --docker) MODE="docker"; shift ;;
    --foreground) ACTION="foreground"; shift ;;
    --stop) ACTION="stop"; shift ;;
    --status) ACTION="status"; shift ;;
    --port) PORT="$2"; shift 2 ;;
    *) echo "Usage: $0 [--docker] [--foreground] [--stop] [--status] [--port 8070]" >&2; exit 2 ;;
  esac
done

if [ "$ACTION" = "stop" ]; then
  if [ "$MODE" = "docker" ]; then
    docker compose -f "$SCRIPT_DIR/docker-compose.yml" down
    exit 0
  fi
  if [ -f "$PID_FILE" ]; then
    PID="$(cat "$PID_FILE")"
    if kill -0 "$PID" 2>/dev/null; then
      kill "$PID"
      echo "Stopped local Apollo demo (pid=$PID)."
    fi
    rm -f "$PID_FILE"
  else
    echo "Local Apollo demo is not running."
  fi
  exit 0
fi

if [ "$ACTION" = "status" ]; then
  if curl -sf "http://127.0.0.1:${PORT}/health" >/dev/null 2>&1; then
    echo "Local Apollo Portal is RUNNING at http://apollo.localhost:${PORT}"
  else
    echo "Local Apollo Portal is STOPPED (expected port ${PORT})."
    exit 1
  fi
  exit 0
fi

if [ "$MODE" = "docker" ]; then
  echo "Starting official Apache Apollo QuickStart via Docker Compose on port ${PORT}..."
  docker compose -f "$SCRIPT_DIR/docker-compose.yml" up -d
  echo "Apollo Portal URL: http://apollo.localhost:${PORT} (login: apollo / admin)"
  exit 0
fi

if [ "$ACTION" = "foreground" ]; then
  exec python3 "$SCRIPT_DIR/mock_apollo_portal.py" --host 127.0.0.1 --port "$PORT"
fi

if curl -sf "http://127.0.0.1:${PORT}/health" >/dev/null 2>&1; then
  echo "Local Apollo Portal demo is already running at http://apollo.localhost:${PORT}"
  exit 0
fi

nohup python3 "$SCRIPT_DIR/mock_apollo_portal.py" --host 127.0.0.1 --port "$PORT" >"$LOG_FILE" 2>&1 &
echo $! > "$PID_FILE"

for _ in $(seq 1 20); do
  if curl -sf "http://127.0.0.1:${PORT}/health" >/dev/null 2>&1; then
    echo "Local Apollo Portal demo started (pid=$(cat "$PID_FILE"))"
    echo "  URL:         http://apollo.localhost:${PORT}/signin"
    echo "  Credentials: apollo / admin"
    echo "  Stop:        $0 --stop"
    exit 0
  fi
  sleep 0.2
done

echo "Failed to start local Apollo Portal demo. Check log: $LOG_FILE" >&2
exit 1
