#!/usr/bin/env bash
# Install persistent user systemd units for Neon Founder v2 documentary capture.
# Units live under ~/.config/systemd/user/ (survive VM stops & base image updates)
# and run cleanly with nobody attached without blocking Repose idle-freeze.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || pwd)"
UNIT_DIR="${HOME}/.config/systemd/user"
mkdir -p "$UNIT_DIR"

cat <<EOF > "$UNIT_DIR/neon-browser-capture.service"
[Unit]
Description=Neon Founder v2 passive CDP browser capture daemon
After=default.target

[Service]
Type=simple
WorkingDirectory=$ROOT_DIR
ExecStart=/usr/bin/python3 $SCRIPT_DIR/browser-recorder.py --sensitive-mode record --idle-stop 60 --max-segment-seconds 600 --max-segment-mb 80 --max-gb 8.0
Restart=on-failure
RestartSec=5
Nice=10
IOSchedulingClass=best-effort
IOSchedulingPriority=6

[Install]
WantedBy=default.target
EOF

cat <<EOF > "$UNIT_DIR/neon-session-harvest.service"
[Unit]
Description=Neon Founder v2 agent transcript & fleet harvester

[Service]
Type=oneshot
WorkingDirectory=$ROOT_DIR
ExecStart=/usr/bin/python3 $SCRIPT_DIR/harvest-sessions.py
ExecStart=/usr/bin/python3 $SCRIPT_DIR/ingest-fleet.py
Nice=15
IOSchedulingClass=idle
EOF

cat <<EOF > "$UNIT_DIR/neon-session-harvest.timer"
[Unit]
Description=Harvest Neon Founder agent transcripts & fleet events every 30 minutes

[Timer]
OnCalendar=*:0/30
Persistent=true

[Install]
WantedBy=timers.target
EOF

systemctl --user daemon-reload
bash "$SCRIPT_DIR/install-tmux-hooks.sh"
echo "Installed units in $UNIT_DIR:"
echo "  - neon-browser-capture.service"
echo "  - neon-session-harvest.service"
echo "  - neon-session-harvest.timer"
echo "Enable them on the Founder VM with:"
echo "  systemctl --user enable --now neon-browser-capture.service neon-session-harvest.timer"
