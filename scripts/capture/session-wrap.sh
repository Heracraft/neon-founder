#!/usr/bin/env bash
# Record a manual interactive terminal session or command into a real,
# secret-scrubbed asciinema v2 `.cast` file (and optionally render 1080p MP4).
# NOTE: tmux windows & `repose triggers` are ALSO recorded automatically once
# `scripts/capture/install-tmux-hooks.sh` (or `install-systemd.sh`) is installed.
#
# Usage:
#   scripts/capture/session-wrap.sh [--render] [label] [-- command ...]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || pwd)"

RENDER=0
if [[ "${1:-}" == "--render" ]]; then
  RENDER=1
  shift
fi

LABEL="session"
if [[ $# -gt 0 && "${1:-}" != "--" ]]; then
  LABEL="$1"
  shift
fi
if [[ "${1:-}" == "--" ]]; then
  shift
fi

DAY="$(date -u +%Y-%m-%d)"
TS="$(date -u +%H-%M-%S)"
SAFE_LABEL="$(printf '%s' "$LABEL" | tr -cd 'a-zA-Z0-9._-')"
OUT_DIR="${OUT_DIR:-$ROOT_DIR/captures/casts/$DAY}"
mkdir -p "$OUT_DIR"

CAST_FILE="$OUT_DIR/${TS}_${SAFE_LABEL:-session}.cast"

scrub_on_exit() {
  local target="$1"
  if [[ -f "$target" ]]; then
    if [[ -n "${SECRETS_DIR:-}" ]]; then
      python3 "$SCRIPT_DIR/secret_scrub.py" --secrets-dir "$SECRETS_DIR" --in-place "$target" 2>/dev/null || true
    else
      python3 "$SCRIPT_DIR/secret_scrub.py" --in-place "$target" 2>/dev/null || true
    fi
  fi
}

if command -v asciinema >/dev/null 2>&1; then
  trap 'scrub_on_exit "$CAST_FILE"' EXIT
  if [[ "$#" -gt 0 ]]; then
    CMD_STR="$(printf '%q ' "$@")"
    asciinema rec --overwrite --idle-time-limit 2 --title "$LABEL" --command "$CMD_STR" "$CAST_FILE"
  else
    asciinema rec --overwrite --idle-time-limit 2 --title "$LABEL" "$CAST_FILE"
  fi
  scrub_on_exit "$CAST_FILE"
  trap - EXIT
  echo "Saved scrubbed asciinema recording: $CAST_FILE"
  if [[ "$RENDER" -eq 1 ]]; then
    python3 "$SCRIPT_DIR/render-cast.py" "$CAST_FILE"
  fi
elif command -v script >/dev/null 2>&1; then
  LOG_FILE="$ROOT_DIR/captures/terminal/${DAY}_${TS}_${SAFE_LABEL:-session}.typescript"
  TIME_FILE="$ROOT_DIR/captures/terminal/${DAY}_${TS}_${SAFE_LABEL:-session}.timing"
  mkdir -p "$(dirname "$LOG_FILE")"
  trap 'scrub_on_exit "$LOG_FILE"' EXIT
  if [[ "$#" -gt 0 ]]; then
    script -q -e --timing="$TIME_FILE" -c "$*" "$LOG_FILE"
  else
    script -q -e --timing="$TIME_FILE" "$LOG_FILE"
  fi
  echo "Note: asciinema not installed; saved util-linux typescript to $LOG_FILE (run scripts/capture/install-deps.sh for real .cast video)."
else
  echo "ERROR: neither asciinema nor util-linux script is available." >&2
  exit 1
fi
