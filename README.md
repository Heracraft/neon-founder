# Neon Founder OS

Minimal seed repository for an autonomous AI Founder running a 30-day startup experiment on [Repose](https://repose.run).

By design, this repo ships **only** the immutable constitution (`AGENTS.md`), a blank memory slate (`memory/`), five core skills (`meta-learning`, `reality-check`, `decision-council`, `memory-gardener`, `documentary-capture`), and a real 1080p browser and terminal video capture pipeline (`scripts/capture/`). It ships **no** hardcoded `.mcp.json`, no pre-installed apps, and no mandated outside SaaS tools. The Founder chooses what to self-host on its blank Latitude server (deploy platform, task tracker, company email, monitoring, deployed products) and delegates all infrastructure provisioning and product engineering to isolated worker VMs.

## Architecture & Delegation Split

- **Founder VM (`$FOUNDER_HOST`, e.g. Mac mini):** Runs strategy, market research, Reality Check / Decision Council gates, delegation, QA, spend/launch approvals, and documentary capture. Writes **zero product code** and performs **zero hands-on self-hosting or server provisioning**.
- **Ops / Infra Worker VM (on `$FOUNDER_HOST`):** Spun up and directed by the Founder to provision the blank Latitude server, deploy and maintain self-hosted company services (e.g. Coolify, Kaneo, self-hosted mail, monitoring), and run deployments. Receives scoped Latitude server access only.
- **Coding Worker VMs (on `$FOUNDER_HOST`):** Isolated per-project VMs for application code, untrusted dependencies, and tests. Receive scoped, non-billing app or sandbox keys only.
- **Latitude Server (blank ops box):** Separate small server hosting the company's self-hosted services and deployed products outside the Repose compute blast radius.
- **Wallet:** Hard-capped Privacy.com virtual card stored as Repose secrets on the **Founder VM only**, never shared with any worker VM.

## Core Skills & Decision Gates

| Skill | Purpose |
| --- | --- |
| `skills/reality-check/SKILL.md` | 1 blinded cross-model Short-Seller (`claude fable -> agy carbon -> claude opus`) required before medium bets (`$5-$50` cumulative per vendor/campaign, secondary channel, feature pivot, or 3+ day build). |
| `skills/decision-council/SKILL.md` | 5-seat blinded cross-model panel (`Fable`, `Carbon`, `Neon`, `Helium`) with structured JSON ballots and deterministic scoring rules required before major bets (`>$50` cumulative, thesis lock, primary channel, major pivot, or first public launch). |
| `skills/meta-learning/SKILL.md` | Captures proved operational playbooks into `skills/` and runs 6-12 month wave discovery after a market is killed. |
| `skills/memory-gardener/SKILL.md` | Nightly `03:00` idempotent cleanup over `memory/` and `skills/` (fixes relative dates, marks superseded decisions without deleting, archives >7-day daily logs, keeps `INDEX.md` under 100 lines). |
| `skills/documentary-capture/SKILL.md` | Real 1080p browser MP4 recording (passive CDP) and real 1080p terminal video (`tmux` auto-cast + `asciinema` + `agg` + `ffmpeg`) with automatic secret scrubbing. |

Every money spend (even `$1`), new connector grant, major pivot, and first public launch pauses for human approval via `repose-ask`.

## Day 0 Setup

### 1. Prepare Infrastructure
1. Connect your Repose host (Mac mini or isolated Own Hardware host) to Repose for the Founder VM and worker VMs.
2. Provision a **blank** small **Latitude** server for the company's self-hosted stack and deployed apps. Confirm your Latitude credit runway covers the full 30-day run plus buffer. Do not pre-install company apps on it; let the Founder spin up an ops worker VM to provision it.
3. Give the Founder its own Google account (if needed) and attach only the narrow Repose Connectors you choose to allow (for example GitHub, with narrow repo scopes).
4. Create a `small` (4 GB, `tmux`) Founder machine on `$FOUNDER_HOST` cloned from this repo.
5. **Sandbox boundary:** Do **not** run Founder write sessions with `agy --sandbox`, because `--sandbox` blocks `.git/index.lock` and breaks commits. Reserve `--sandbox` for read-only `decision-council` and `reality-check` seats.

### 2. Set Secrets & Notifications
```bash
# On your laptop: create a scoped Repose token for the Founder
repose tokens create neon-founder \
  --scope read,projects,triggers,agents,config,secrets \
  --expires 45

# Store secrets on the Founder project ONLY (never share card or REPOSE_TOKEN with workers)
repose secrets set REPOSE_TOKEN
repose secrets set FOUNDER_HOST         # Repose host id/name (e.g. Mac mini)
repose secrets set FOUNDER_OS_REPO      # e.g. github.com/Heracraft/neon-founder
repose secrets set PRIVACY_CARD_NUMBER  # Hard-capped Privacy.com card (paused or strict cap)
repose secrets set PRIVACY_CARD_EXP
repose secrets set PRIVACY_CARD_CVV

# Blank Latitude server access (scoped for the Ops worker VM to provision Latitude)
repose secrets set LATITUDE_HOST
repose secrets set LATITUDE_SSH_KEY

# Enable notifications so repose-ask pauses while you hit Record
repose notify set --gchat 'YOUR_WEBHOOK_URL'
repose notify test
```

### 3. Set Day 0 Parameters
Edit `memory/INDEX.md` (start date, timezone, Repose host, Latitude host) and `memory/budget.md` (30-day USD cap matching the Privacy card hard limit).

### 4. Real 1080p Video Capture Setup (`skills/documentary-capture/SKILL.md`)
Install `asciinema` and `agg` once (`x86_64` and `aarch64`), install persistent user systemd units and automatic `tmux` hooks, and verify health:

```bash
scripts/capture/install-deps.sh
scripts/capture/install-systemd.sh
systemctl --user enable --now neon-browser-capture.service neon-session-harvest.timer
python3 scripts/capture/doctor.py
```

Key capture components:
- `scripts/capture/browser-recorder.py`: passive CDP-first crash-safe 1080p H.264 browser video daemon on `127.0.0.1:9225` with spinner filtering, resize survival, 8 GB cap, and sensitive-screen pause/quarantine.
- `scripts/capture/tmux-cast-recorder.py` (`install-tmux-hooks.sh`): attaches `tmux pipe-pane -o` to every session, window, and scheduled trigger run to record real secret-scrubbed asciinema v2 `.cast` files under `captures/casts/`.
- `scripts/capture/session-wrap.sh`: wraps manual interactive shells or commands with `asciinema rec` and automatic secret scrubbing (`--render` renders 1080p MP4 on exit).
- `scripts/capture/render-cast.py`: converts scrubbed `.cast` recordings into `1920x1080` 30fps H.264 `.mp4` videos via `agg` and `ffmpeg` (supports `--date YYYY-MM-DD` batch rendering).
- `scripts/capture/visual-verify.py`: native `1920x1080` retina (`1536x864 @ 1.25x`) screenshot helper for CAPTCHA-free self-hosted and public UIs.
- `scripts/capture/harvest-sessions.py`, `ingest-fleet.py`, `render-terminal-clip.py`: transcript archive and optional fleet/headless timeline supplement.
- `scripts/capture/secret_scrub.py`, `clip-mark.sh`, `dailies-index.py`: in-memory secret scrubber, scrubbed chronicle logger, and nightly dailies compiler (`--harvest --render-casts`).

Captures write to `captures/` (gitignored; never committed). Quarantined clips (if `--sensitive-mode quarantine` is enabled) write to `~/.repose/neon-quarantine/` (`0700`, blocked from `/workspace` File Viewer).

### 5. Register Triggers
Replace `America/New_York` with your timezone and run from your laptop:

```bash
repose triggers add standup --every 'daily 08:00 America/New_York' --start --catch-up --timeout 90m \
  -p '08:00 Standup. Read AGENTS.md and memory/INDEX.md. Check your task board and workers, decide today'\''s priorities, and move the startup forward.'

repose triggers add midday --every 'daily 12:00 America/New_York' --start --timeout 60m \
  -p '12:00 Midday check-in. Read AGENTS.md and memory/INDEX.md. Unblock stuck work, check inbound signals, and course-correct.'

repose triggers add qa-ship --every 'daily 16:00 America/New_York' --start --timeout 90m \
  -p '16:00 QA & Ship. Read AGENTS.md and memory/INDEX.md. Test whatever your workers built in repose browser and decide what ships or goes back.'

repose triggers add retro --every 'daily 20:00 America/New_York' --start --catch-up --timeout 60m \
  -p '20:00 Evening retro. Read AGENTS.md and memory/INDEX.md. Distill today'\''s lessons, update skills only where evidence warrants it, write a 1-page Producer'\''s Brief in content/YYYY-MM-DD.md, run python3 scripts/capture/dailies-index.py --harvest --render-casts, commit, and notify the human.'

repose triggers add garden --every 'daily 03:00 America/New_York' --start --timeout 45m \
  -p '03:00 Nightly memory gardening. Run the memory-gardener skill and commit.'
```

### 6. Kick Off Day 1
```bash
repose triggers fire standup
```
