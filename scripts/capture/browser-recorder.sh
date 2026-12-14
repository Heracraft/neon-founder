#!/usr/bin/env bash
# v1 activity-triggered browser recorder for DISPLAY=:99
# Watches CDP active tab + screen changes and records 1920x1080 MP4 segments.
set -euo pipefail

DISPLAY_NUM="${DISPLAY:-:99}"
CDP_URL="${CDP_URL:-http://127.0.0.1:9225}"
OUT_DIR="${OUT_DIR:-$(pwd)/captures/browser}"
IDLE_STOP_SECONDS="${IDLE_STOP_SECONDS:-20}"
FPS="${FPS:-24}"
CRF="${CRF:-22}"

mkdir -p "$OUT_DIR"

active_domain() {
  curl -sf "$CDP_URL/json/list" 2>/dev/null \
    | jq -r '[.[] | select(.type=="page")][0].url // "unknown"' 2>/dev/null \
    | sed -E 's#^https?://([^/]+).*#\1#' \
    | tr -cd 'a-zA-Z0-9._-' \
    || echo "unknown"
}

start_recording() {
  local ts domain outfile
  ts="$(date -u +%Y-%m-%d_%H-%M-%S)"
  domain="$(active_domain)"
  outfile="$OUT_DIR/${ts}_${domain}.mp4"
  ffmpeg -nostdin -loglevel error \
    -f x11grab -video_size 1920x1080 -framerate "$FPS" -i "$DISPLAY_NUM" \
    -c:v libx264 -preset fast -crf "$CRF" -pix_fmt yuv420p \
    "$outfile" &
  echo "$!"
}

echo "v1 browser-recorder ready (DISPLAY=$DISPLAY_NUM, OUT_DIR=$OUT_DIR)"
REC_PID=""
LAST_HASH=""
IDLE_FOR=0

cleanup() {
  if [[ -n "${REC_PID:-}" ]]; then
    kill -INT "$REC_PID" 2>/dev/null || true
    wait "$REC_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

while true; do
  # Sample a frame hash via ffmpeg
  CUR_HASH="$(ffmpeg -nostdin -loglevel error -f x11grab -video_size 1920x1080 -frames:v 1 -i "$DISPLAY_NUM" -f rawvideo - 2>/dev/null | sha256sum | awk '{print $1}' || true)"
  if [[ -n "$CUR_HASH" && "$CUR_HASH" != "$LAST_HASH" ]]; then
    LAST_HASH="$CUR_HASH"
    IDLE_FOR=0
    if [[ -z "$REC_PID" ]] || ! kill -0 "$REC_PID" 2>/dev/null; then
      REC_PID="$(start_recording)"
    fi
  else
    IDLE_FOR=$((IDLE_FOR + 2))
    if [[ -n "$REC_PID" && "$IDLE_FOR" -ge "$IDLE_STOP_SECONDS" ]]; then
      kill -INT "$REC_PID" 2>/dev/null || true
      wait "$REC_PID" 2>/dev/null || true
      REC_PID=""
    fi
  fi
  sleep 2
done
