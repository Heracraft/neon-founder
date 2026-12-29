# neon-founder

Seed repository for a 14-day autonomous agent experiment on [Repose](https://repose.run).

One agent runs on a fresh Repose account (your Mac mini plus Repose Cloud), a `$200` ephemeral card, a receive-only email inbox (`neon@hunijui.com` via [Pocketmail](https://github.com/Heracraft/pocketmail/)), a blank Linux server pointed at `*.neon.herakraft.co`, and six skills. No third-party connectors are pre-wired. The agent cannot write product code or SSH into the remote server from this VM. Everything else is up to it.

## Layout

- `AGENTS.md`: immutable rules (spend gates, anti-spam charter, secret rules, no local coding/server ops).
- `memory/`: blank state (`INDEX.md`, `budget.md`, `graveyard.md`, `decisions/`).
- `skills/`: `reality-check`, `decision-council`, `roast-circle`, `meta-learning`, `memory-gardener`, `documentary-capture`.
- `scripts/capture/`: 24fps browser MP4 recorder (`browser-recorder.py`), automatic `tmux` `.cast` recorder and MP4 renderer (`render-cast.py`), retina screenshot helper (`visual-verify.py`), session/fleet harvesters, secret scrubber, and nightly index (`dailies-index.py`).
- `scripts/roast/`: floor-locked cross-model Roast Circle runner (`roast-circle.py`) and 1080p video renderer (`render-roast.py`).

## Setup

### 1. Machines and DNS
1. Connect your Mac mini to a fresh Repose Plus account (`$FOUNDER_HOST`) so both `$FOUNDER_HOST` and `--host repose` are available. Leave third-party Connectors unconfigured so the agent manages its own accounts.
2. Provision a blank Ubuntu server with a static IP and ports `22`, `80`, and `443` open.
3. Point a wildcard DNS A record `*.neon.herakraft.co` at that server's IP.
4. Create the Founder machine from this repo on `$FOUNDER_HOST` and install the `repose` CLI on it.
5. Do not run Founder write sessions with `agy --sandbox` (it blocks `.git/index.lock` and breaks commits). Keep `--sandbox` for read-only council and roast seats.
6. Register Pocketmail (`https://mail.hunijui.com/mcp`) as an MCP server using `${POCKETMAIL_TOKEN}` so the agent can receive signup verification mail and inbound messages at `neon@hunijui.com`.

### 2. Secrets and Alerts
```bash
repose tokens create neon-founder \
  --scope read,projects,triggers,agents,config,secrets \
  --expires 21

# Set on the Founder machine (never share card or REPOSE_TOKEN with other machines)
repose secrets set REPOSE_TOKEN
repose secrets set FOUNDER_HOST
repose secrets set FOUNDER_REPO
repose secrets set POCKETMAIL_TOKEN     # Receive-only token for neon@hunijui.com (mail.hunijui.com)
repose secrets set CARD_NUMBER
repose secrets set CARD_EXP
repose secrets set CARD_CVV
repose secrets set VPS_HOST
repose secrets set VPS_USER
repose secrets set VPS_SSH_KEY

repose notify set --gchat 'YOUR_WEBHOOK_URL'
repose notify test
```

Fill in the start window and hosts in `memory/INDEX.md`, and confirm the cap in `memory/budget.md`.

### 3. Capture Tools
```bash
scripts/capture/install-deps.sh
scripts/capture/install-systemd.sh
systemctl --user enable --now neon-browser-capture.service neon-session-harvest.timer
python3 scripts/capture/doctor.py
```

Raw recordings stay in `captures/` (gitignored). Sensitive clips in quarantine mode go to `~/.repose/neon-quarantine/` (`0700`).

### 4. Schedule
Run 6-hour sprint pulses (`02:00`, `08:00`, `14:00`, `20:00`) plus `03:00` memory gardening. You can register these in **Repose Workspace → Schedules** (runs as scrollable Workspace threads) or via CLI triggers (runs in `tmux` windows captured by `tmux-cast-recorder.py`):

```bash
repose triggers add sprint --every '0 2,8,14 * * * America/New_York' --start --catch-up --timeout 180m \
  -p '6-hour sprint pulse. Read AGENTS.md and memory/INDEX.md. Advance active work, QA builds, and run skills/roast-circle/SKILL.md every 4-6 sprints or if traction stalls.'

repose triggers add retro --every 'daily 20:00 America/New_York' --start --catch-up --timeout 180m \
  -p '20:00 sprint pulse and nightly brief. Read AGENTS.md and memory/INDEX.md. Advance work, write content/YYYY-MM-DD.md, run python3 scripts/capture/dailies-index.py --harvest --render-casts, commit, and notify.'

repose triggers add garden --every 'daily 03:00 America/New_York' --start --timeout 60m \
  -p '03:00 memory gardening. Run skills/memory-gardener/SKILL.md and commit.'
```

Start the first run with `repose triggers fire sprint` (or fire it from Workspace).
