#!/usr/bin/env bash
# Append a secret-scrubbed timestamped documentary beat to content/chronicle.jsonl
# Usage:
#   clip-mark.sh [--source founder|worker|kaneo|coolify|deploy] [--media path] <category> <note...>
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE="founder"
MEDIA=""

while [[ "$#" -gt 0 ]]; do
  case "$1" in
    --source)
      SOURCE="${2:?--source requires a value}"
      shift 2
      ;;
    --media)
      MEDIA="${2:?--media requires a value}"
      shift 2
      ;;
    --)
      shift
      break
      ;;
    -*)
      echo "usage: clip-mark.sh [--source SRC] [--media PATH] <category> <note>" >&2
      exit 64
      ;;
    *)
      break
      ;;
  esac
done

CATEGORY="${1:?usage: clip-mark.sh [--source SRC] [--media PATH] <category> <note>}"
shift
RAW_NOTE="${*:?usage: clip-mark.sh [--source SRC] [--media PATH] <category> <note>}"

# Scrub secret values, card numbers, and tokens before writing into git-tracked chronicle
CLEAN_NOTE="$(printf '%s' "$RAW_NOTE" | python3 "$SCRIPT_DIR/secret_scrub.py")"

ROOT_DIR="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || pwd)"
CHRONICLE="$ROOT_DIR/content/chronicle.jsonl"
mkdir -p "$(dirname "$CHRONICLE")"

if [[ -n "$MEDIA" ]]; then
  jq -nc \
    --arg ts "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
    --arg cat "$CATEGORY" \
    --arg note "$CLEAN_NOTE" \
    --arg src "$SOURCE" \
    --arg media "$MEDIA" \
    '{ts: $ts, category: $cat, source: $src, note: $note, media: $media}' >> "$CHRONICLE"
else
  jq -nc \
    --arg ts "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
    --arg cat "$CATEGORY" \
    --arg note "$CLEAN_NOTE" \
    --arg src "$SOURCE" \
    '{ts: $ts, category: $cat, source: $src, note: $note}' >> "$CHRONICLE"
fi
