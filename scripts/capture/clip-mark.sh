#!/usr/bin/env bash
# Append a secret-scrubbed timestamped documentary beat to content/chronicle.jsonl
# Usage:
#   clip-mark.sh [--source founder|worker|kaneo|coolify|deploy] [--media path] [--secrets-dir DIR] [--no-secrets-dir] <category> <note...>
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE="founder"
MEDIA=""
SECRETS_DIR_OPT="${SECRETS_DIR:-}"
NO_SECRETS_DIR=0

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
    --secrets-dir)
      SECRETS_DIR_OPT="${2:?--secrets-dir requires a value}"
      shift 2
      ;;
    --no-secrets-dir)
      NO_SECRETS_DIR=1
      shift
      ;;
    --)
      shift
      break
      ;;
    -*)
      echo "usage: clip-mark.sh [--source SRC] [--media PATH] [--secrets-dir DIR] [--no-secrets-dir] <category> <note>" >&2
      exit 64
      ;;
    *)
      break
      ;;
  esac
done

CATEGORY="${1:?usage: clip-mark.sh [--source SRC] [--media PATH] [--secrets-dir DIR] [--no-secrets-dir] <category> <note>}"
shift
RAW_NOTE="${*:?usage: clip-mark.sh [--source SRC] [--media PATH] [--secrets-dir DIR] [--no-secrets-dir] <category> <note>}"

SCRUB_ARGS=()
if [[ "$NO_SECRETS_DIR" -eq 1 ]]; then
  SCRUB_ARGS+=(--no-secrets-dir)
elif [[ -n "$SECRETS_DIR_OPT" ]]; then
  SCRUB_ARGS+=(--secrets-dir "$SECRETS_DIR_OPT")
fi

scrub_val() {
  printf '%s' "$1" | python3 "$SCRIPT_DIR/secret_scrub.py" "${SCRUB_ARGS[@]}"
}

# Scrub all fields before writing into git-tracked chronicle
CLEAN_CAT="$(scrub_val "$CATEGORY")"
CLEAN_SRC="$(scrub_val "$SOURCE")"
CLEAN_NOTE="$(scrub_val "$RAW_NOTE")"
CLEAN_MEDIA=""
if [[ -n "$MEDIA" ]]; then
  if [[ "$MEDIA" =~ ^https?:// ]]; then
    SAN_MEDIA="$(python3 "$SCRIPT_DIR/secret_scrub.py" --sanitize-url "$MEDIA")"
    CLEAN_MEDIA="$(scrub_val "$SAN_MEDIA")"
  else
    CLEAN_MEDIA="$(scrub_val "$MEDIA")"
  fi
fi

ROOT_DIR="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || pwd)"
CHRONICLE="$ROOT_DIR/content/chronicle.jsonl"
mkdir -p "$(dirname "$CHRONICLE")"

if [[ -n "$CLEAN_MEDIA" ]]; then
  jq -nc \
    --arg ts "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
    --arg cat "$CLEAN_CAT" \
    --arg note "$CLEAN_NOTE" \
    --arg src "$CLEAN_SRC" \
    --arg media "$CLEAN_MEDIA" \
    '{ts: $ts, category: $cat, source: $src, note: $note, media: $media}' >> "$CHRONICLE"
else
  jq -nc \
    --arg ts "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
    --arg cat "$CLEAN_CAT" \
    --arg note "$CLEAN_NOTE" \
    --arg src "$CLEAN_SRC" \
    '{ts: $ts, category: $cat, source: $src, note: $note}' >> "$CHRONICLE"
fi
