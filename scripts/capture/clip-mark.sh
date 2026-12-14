#!/usr/bin/env bash
# Append a timestamped documentary beat to content/chronicle.jsonl
set -euo pipefail

CATEGORY="${1:?usage: clip-mark.sh <category> <note>}"
shift
NOTE="${*:?usage: clip-mark.sh <category> <note>}"

ROOT_DIR="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
CHRONICLE="$ROOT_DIR/content/chronicle.jsonl"
mkdir -p "$(dirname "$CHRONICLE")"

jq -nc \
  --arg ts "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  --arg cat "$CATEGORY" \
  --arg note "$NOTE" \
  '{ts: $ts, category: $cat, note: $note}' >> "$CHRONICLE"
