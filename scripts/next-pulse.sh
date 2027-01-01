#!/usr/bin/env bash
set -euo pipefail

SECRET_FILE="/run/repose/secrets/REPOSE_TOKEN"
PROJECT_JSON="${HOME}/.repose/project.json"
STATE_DIR="${HOME}/.repose"
LOG_FILE="${STATE_DIR}/neon-burst-log.txt"
LOCK_FILE="${STATE_DIR}/neon-burst.lock"

if [ "${1:-}" = "--fire-now" ]; then
  PROJECT_ID="$2"
  TRIGGER="$3"
  [ -e "$SECRET_FILE" ] || exit 1
  curl -fsS -X POST \
    -K <(printf 'header = "Authorization: Bearer %s"\n' "$(cat "$SECRET_FILE")") \
    -H 'Content-Type: application/json' \
    -d '{}' \
    "https://api.repose.run/v1/projects/${PROJECT_ID}/triggers/${TRIGGER}/fire" >/dev/null
  exit 0
fi

TRIGGER="${1:-sprint}"
DELAY_S="${NEON_PULSE_DELAY_S:-90}"
MAX_BURSTS="${NEON_MAX_BURSTS:-2}"
WINDOW_S="${NEON_BURST_WINDOW_S:-7200}"

[ -e "$SECRET_FILE" ] || { echo "next-pulse: REPOSE_TOKEN secret not set" >&2; exit 1; }
[ -f "$PROJECT_JSON" ] || { echo "next-pulse: $PROJECT_JSON missing" >&2; exit 1; }
PROJECT_ID="$(jq -r '.project_id // empty' "$PROJECT_JSON")"
[ -n "$PROJECT_ID" ] || { echo "next-pulse: project_id missing in $PROJECT_JSON" >&2; exit 1; }

mkdir -p "$STATE_DIR"
exec 9>"$LOCK_FILE"
flock -x 9

NOW="$(date +%s)"
CUTOFF=$((NOW - WINDOW_S))
RECENT=""
COUNT=0
if [ -f "$LOG_FILE" ]; then
  while IFS= read -r ts; do
    if [[ "$ts" =~ ^[0-9]+$ ]] && [ "$ts" -ge "$CUTOFF" ]; then
      RECENT+="${ts}"$'\n'
      COUNT=$((COUNT + 1))
    fi
  done < "$LOG_FILE"
fi

if [ "$COUNT" -ge "$MAX_BURSTS" ]; then
  printf '%s' "$RECENT" > "$LOG_FILE"
  echo "next-pulse: burst cap reached (${COUNT}/${MAX_BURSTS} in ${WINDOW_S}s); park and wait for next scheduled heartbeat."
  exit 0
fi

RECENT+="${NOW}"$'\n'
printf '%s' "$RECENT" > "$LOG_FILE"
NEW_COUNT=$((COUNT + 1))

systemctl --user stop neon-next-pulse.timer neon-next-pulse.service 2>/dev/null || true
systemctl --user reset-failed neon-next-pulse.timer neon-next-pulse.service 2>/dev/null || true

SELF="$(readlink -f "$0")"
systemd-run --user --unit=neon-next-pulse --on-active="${DELAY_S}s" --collect \
  "$SELF" --fire-now "$PROJECT_ID" "$TRIGGER" >/dev/null

echo "next-pulse: scheduled fresh zero-context '${TRIGGER}' thread in ${DELAY_S}s (burst ${NEW_COUNT}/${MAX_BURSTS} in 2h window). Exit this turn now."
