#!/usr/bin/env bash
# v2 optional interactive terminal recorder wrapper.
# NOTE: `repose triggers` and `/workspace` sessions are captured automatically
# by `scripts/capture/harvest-sessions.py` with zero wrapper needed.
# Use this script only when you explicitly want raw PTY typescripts of a manual
# interactive shell; it uses stock Ubuntu `script` (always installed) and scrubs
# secrets on exit.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || pwd)"
OUT_DIR="${OUT_DIR:-$ROOT_DIR/captures/terminal}"
mkdir -p "$OUT_DIR"

LABEL="${1:-session}"
shift || true
TS="$(date -u +%Y-%m-%d_%H-%M-%S)"
SAFE_LABEL="$(printf '%s' "$LABEL" | tr -cd 'a-zA-Z0-9._-')"
LOG_FILE="$OUT_DIR/${TS}_${SAFE_LABEL:-session}.typescript"
TIME_FILE="$OUT_DIR/${TS}_${SAFE_LABEL:-session}.timing"

scrub_on_exit() {
  if [[ -f "$LOG_FILE" ]]; then
    if [[ -n "${SECRETS_DIR:-}" ]]; then
      python3 "$SCRIPT_DIR/secret_scrub.py" --secrets-dir "$SECRETS_DIR" --in-place "$LOG_FILE" 2>/dev/null || true
    else
      python3 "$SCRIPT_DIR/secret_scrub.py" --in-place "$LOG_FILE" 2>/dev/null || true
    fi
  fi
}
trap scrub_on_exit EXIT

if command -v script >/dev/null 2>&1; then
  if [[ "$#" -gt 0 ]]; then
    script -q -e --timing="$TIME_FILE" -c "$*" "$LOG_FILE"
  else
    script -q -e --timing="$TIME_FILE" "$LOG_FILE"
  fi
else
  echo "ERROR: util-linux 'script' is unavailable; rely on harvest-sessions.py." >&2
  exit 1
fi
