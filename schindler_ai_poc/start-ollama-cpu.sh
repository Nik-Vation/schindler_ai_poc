#!/usr/bin/env zsh
# start-ollama-cpu.sh
# macOS helper to start Ollama in CPU-only mode and wait until it's ready

set -u

SCRIPT_NAME="start-ollama-cpu.sh"
OLLAMA_BIN=""
PERSIST=0
DRY_RUN=0
LOG="/tmp/ollama-serve.log"

show_help() {
  cat <<EOF
Usage: $SCRIPT_NAME [--persist] [--path /full/path/to/ollama] [--dry-run] [--help]

Options:
  --persist          Append 'export OLLAMA_NO_GPU=1' to your ~/.zshrc if not present
  --path <path>      Use the given Ollama binary path instead of searching PATH
  --dry-run          Print actions without starting Ollama
  --help             Show this help

This script sets `OLLAMA_NO_GPU=1`, kills any running Ollama, starts
`ollama serve` in the background, and waits until the HTTP API responds.
EOF
}

# Parse args
while [[ $# -gt 0 ]]; do
  case "$1" in
    --persist)
      PERSIST=1; shift;;
    --path)
      if [[ -z ${2:-} ]]; then
        echo "--path requires an argument"; exit 2
      fi
      OLLAMA_BIN="$2"; shift 2;;
    --dry-run)
      DRY_RUN=1; shift;;
    --help|-h)
      show_help; exit 0;;
    *)
      echo "Unknown arg: $1"; show_help; exit 2;;
  esac
done

echo "Setting OLLAMA_NO_GPU=1 for this session..."
export OLLAMA_NO_GPU=1

if [[ $PERSIST -eq 1 ]]; then
  ZSHRC="$HOME/.zshrc"
  if grep -q "^\s*export OLLAMA_NO_GPU=1\b" "$ZSHRC" 2>/dev/null; then
    echo "OLLAMA_NO_GPU already persisted in $ZSHRC"
  else
    echo "Exporting OLLAMA_NO_GPU=1 to $ZSHRC"
    echo "\n# Persist CPU-only mode for Ollama" >> "$ZSHRC"
    echo "export OLLAMA_NO_GPU=1" >> "$ZSHRC"
    echo "Added to $ZSHRC — reopen your shell to make it permanent in new sessions."
  fi
fi

# Find Ollama binary if not provided
if [[ -z "$OLLAMA_BIN" ]]; then
  OLLAMA_BIN="$(command -v ollama 2>/dev/null || true)"
  if [[ -z "$OLLAMA_BIN" ]]; then
    # Try common Homebrew locations
    if [[ -x "/opt/homebrew/bin/ollama" ]]; then
      OLLAMA_BIN="/opt/homebrew/bin/ollama"
    elif [[ -x "/usr/local/bin/ollama" ]]; then
      OLLAMA_BIN="/usr/local/bin/ollama"
    fi
  fi
fi

if [[ -z "$OLLAMA_BIN" || ! -x "$OLLAMA_BIN" ]]; then
  echo "ERROR: Ollama binary not found. Provide with --path or install Ollama and ensure it's on PATH."
  exit 3
fi

echo "Using Ollama binary: $OLLAMA_BIN"

# Kill existing Ollama processes (if any)
if pgrep -x ollama >/dev/null 2>&1; then
  echo "Stopping existing Ollama processes..."
  pkill -x ollama || true
  sleep 2
else
  echo "No existing Ollama processes running."
fi

# Check port 11434
if lsof -iTCP:11434 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "Warning: Port 11434 is already in use. Make sure nothing else is using it."
else
  echo "Port 11434 appears free."
fi

START_CMD=("$OLLAMA_BIN" "serve")
echo "Start command: ${START_CMD[*]}"

if [[ $DRY_RUN -eq 1 ]]; then
  echo "Dry run — not starting Ollama."
  exit 0
fi

echo "Starting Ollama in CPU-only mode (logs: $LOG) ..."
nohup "${START_CMD[@]}" >"$LOG" 2>&1 &
PID=$!
echo $PID > /tmp/ollama-serve.pid
sleep 1

echo "Waiting for Ollama server to become ready on http://127.0.0.1:11434/v1/models ..."
READY=0
for i in {1..60}; do
  status=$(curl -s -o /dev/null -w "%{http_code}" --max-time 2 http://127.0.0.1:11434/v1/models || true)
  if [[ "$status" = "200" ]]; then
    READY=1
    break
  fi
  sleep 2
done

if [[ $READY -eq 1 ]]; then
  echo "✅ Ollama server is ready on CPU-only mode. PID: $PID"
  echo "You can run Ollama API calls now (port 11434)."
  exit 0
else
  echo "ERROR: Ollama server did not respond within expected time. Check the log: $LOG"
  echo "Tail the log with: tail -n 200 $LOG"
  exit 4
fi
