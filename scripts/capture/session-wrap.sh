#!/usr/bin/env bash
# v1 asciinema session wrapper for Founder shells
set -euo pipefail

OUT_DIR="${OUT_DIR:-$(pwd)/captures/terminal}"
mkdir -p "$OUT_DIR"

LABEL="${1:-session}"
shift || true
TS="$(date -u +%Y-%m-%d_%H-%M-%S)"
CAST_FILE="$OUT_DIR/${TS}_${LABEL}.cast"

if ! command -v asciinema >/dev/null 2>&1; then
  echo "asciinema is not installed" >&2
  exit 1
fi

if [[ "$#" -gt 0 ]]; then
  exec asciinema rec --quiet --title "$LABEL" -c "$*" "$CAST_FILE"
else
  exec asciinema rec --quiet --title "$LABEL" "$CAST_FILE"
fi
