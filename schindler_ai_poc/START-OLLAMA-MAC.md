# start-ollama-cpu (macOS)

This repository includes `start-ollama-cpu.sh` — a small zsh helper to start the Ollama server in CPU-only mode on macOS.

Quick usage:

- Make executable (already done in repo):
  - `chmod +x start-ollama-cpu.sh`
- Basic start (session-only):
  - `./start-ollama-cpu.sh`
- Persist the environment variable across new shells:
  - `./start-ollama-cpu.sh --persist`
- If `ollama` isn't on your PATH, provide the path:
  - `./start-ollama-cpu.sh --path /opt/homebrew/bin/ollama`
- Dry run (do not start):
  - `./start-ollama-cpu.sh --dry-run`

Behavior:
- Exports `OLLAMA_NO_GPU=1` for the current shell session (and optionally persists it to `~/.zshrc`).
- Kills existing `ollama` processes (uses `pkill -x ollama`).
- Checks port `11434` and warns if in use.
- Starts `ollama serve` in the background and waits for the HTTP API `http://127.0.0.1:11434/v1/models` to respond with `200` (timeout ~2 minutes).
- Logs are written to `/tmp/ollama-serve.log` and PID stored in `/tmp/ollama-serve.pid`.

Notes:
- The script uses `command -v` to locate the `ollama` binary; if you installed via Homebrew it is usually at `/opt/homebrew/bin/ollama` (Apple Silicon) or `/usr/local/bin/ollama` (Intel).
- The script is intentionally conservative: it waits for a successful HTTP response before reporting readiness.
