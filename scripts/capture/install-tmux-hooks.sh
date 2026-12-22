#!/usr/bin/env bash
# Install idempotent global tmux hooks so every tmux session, window, and split
# (including `repose triggers` runs on a tmux Founder VM) automatically records
# a real secret-scrubbed asciinema v2 `.cast` file under captures/casts/.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RECORDER="$SCRIPT_DIR/tmux-cast-recorder.py"
TMUX_CONF="${TMUX_CONF:-$HOME/.tmux.conf}"
START_MARK="# >>> neon-capture-tmux >>>"
END_MARK="# <<< neon-capture-tmux <<<"

HOOK_CMD="run-shell -b \"python3 ${RECORDER} --attach #{q:socket_path} #{q:pane_id} #{q:session_name} #{q:window_name} #{q:pane_width} #{q:pane_height}\""

touch "$TMUX_CONF"

# Strip any existing managed block cleanly
TMP_CONF="$(mktemp "${TMUX_CONF}.XXXXXX")"
trap 'rm -f "$TMP_CONF"' EXIT
awk -v s="$START_MARK" -v e="$END_MARK" '
  $0 == s { skip = 1; next }
  $0 == e { skip = 0; next }
  !skip { print }
' "$TMUX_CONF" > "$TMP_CONF"

cat <<EOF >> "$TMP_CONF"
$START_MARK
# Auto-record every tmux pane to a secret-scrubbed asciinema v2 .cast file.
# pipe-pane -o is a safe no-op if a pane is already piped.
set-hook -g after-new-session '$HOOK_CMD'
set-hook -g after-new-window '$HOOK_CMD'
set-hook -g after-split-window '$HOOK_CMD'
$END_MARK
EOF

mv -f "$TMP_CONF" "$TMUX_CONF"
trap - EXIT

echo "Updated $TMUX_CONF with automatic tmux .cast recording hooks."

# Apply immediately to any running tmux server on the default socket
if command -v tmux >/dev/null 2>&1 && tmux list-sessions >/dev/null 2>&1; then
  tmux set-hook -g after-new-session "$HOOK_CMD"
  tmux set-hook -g after-new-window "$HOOK_CMD"
  tmux set-hook -g after-split-window "$HOOK_CMD"
  echo "Applied hooks live to running tmux server."
fi
