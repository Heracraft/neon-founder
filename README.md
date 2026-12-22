# Neon Founder OS

Minimal seed repository for an autonomous AI Founder running a 30-day startup experiment on [Repose](https://repose.run).

By design, this repo ships **only** the immutable constitution, a blank memory slate (`INDEX.md`, `budget.md`, `graveyard.md`, `decisions/`), five core skills (`meta-learning`, `reality-check`, `decision-council`, `memory-gardener`, `documentary-capture`), and a v2 capture toolkit (`scripts/capture/`). It contains **no hardcoded `.mcp.json` or pre-wired Kaneo configs**. Everything else (wiring up Kaneo, Coolify, company email with Cloudflare Email Routing + Resend + agent MCPs, hiring workers, QAing builds, and acquiring customers) is for the Founder to figure out and encode into `skills/` over 30 days. `reality-check` runs a blinded cross-model Short-Seller (`claude fable -> agy carbon -> claude opus`) for medium bets (`$5-$50` cumulative per vendor/campaign, secondary channels, feature pivots, 3+ day builds), and `decision-council` runs a 5-seat blinded panel (`Fable`, `Carbon`, `Neon`, `Helium`) with deterministic rules before major thesis, primary channel, pricing, pivot, first launch, or `>$50` cumulative bets.

## Architecture Split

- **Repose host (`$FOUNDER_HOST`, e.g. Mac mini):** Runs the Founder microVM (zero app code) and isolated coding worker microVMs.
- **Latitude server (separate tiny ops box):** Runs the company's self-hosted services (Coolify, Kaneo, company mail services, deployed products). Keeps company state outside the Repose compute blast radius.
- **Wallet:** Hard-capped Privacy.com virtual card stored as Repose secret(s) on the **Founder VM only**, never shared with worker VMs.

## Day 0 Setup

### 1. Prepare Infrastructure
1. Connect your Repose host (Mac mini or isolated Own Hardware host) to Repose for the Founder VM and worker VMs.
2. Provision a small **Latitude** server for the company's self-hosted stack (Coolify, Kaneo, deployed apps). Confirm your Latitude credit runway covers the full 30-day run plus buffer.
3. Give the Founder its own Google account and Repose Connectors (GitHub, Coolify, Cloudflare) with narrow grants.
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

# Optional ops-box credentials once Latitude / Kaneo are ready (or let Founder provision them)
repose secrets set KANEO_API_URL
repose secrets set KANEO_API_KEY

# Enable notifications so repose-ask pauses while you hit Record
repose notify set --gchat 'YOUR_WEBHOOK_URL'
repose notify test
```

### 3. Set Day 0 Parameters
Edit `memory/INDEX.md` (start date, timezone, ops server details) and `memory/budget.md` (30-day USD cap matching the Privacy card hard limit).

### 4. Capture Setup (Real 1080p Video, see `skills/documentary-capture/SKILL.md`)
Install `asciinema` and `agg` once with `scripts/capture/install-deps.sh`, install persistent user systemd units and automatic `tmux` hooks with `scripts/capture/install-systemd.sh`, and check health with `python3 scripts/capture/doctor.py`:
- `scripts/capture/browser-recorder.py` (`browser-recorder.sh`): passive CDP-first crash-safe 1080p H.264 browser video daemon on `127.0.0.1:9225` with spinner filtering, resize survival, disk cap, and sensitive-screen pause/quarantine.
- `scripts/capture/tmux-cast-recorder.py` (`install-tmux-hooks.sh`): attaches `tmux pipe-pane -o` to every session, window, and scheduled trigger run to record real secret-scrubbed asciinema v2 `.cast` files under `captures/casts/`.
- `scripts/capture/session-wrap.sh`: wraps manual interactive shells or commands with `asciinema rec` and automatic secret scrubbing (`--render` renders 1080p MP4 on exit).
- `scripts/capture/render-cast.py`: converts scrubbed `.cast` recordings into crisp `1920x1080` 30fps H.264 `.mp4` videos via `agg` and `ffmpeg` (supports `--date YYYY-MM-DD` batch rendering).
- `scripts/capture/visual-verify.py`: native `1920x1080` retina (`1536x864 @ 1.25x`) screenshot helper for self-hosted/public UIs with CAPTCHA and sensitive-form guard.
- `scripts/capture/harvest-sessions.py`, `ingest-fleet.py`, `render-terminal-clip.py`: transcript archive, metadata-only Kaneo/Coolify/Worker fleet timeline, and ops recap renderer for non-PTY events.
- `scripts/capture/secret_scrub.py`, `clip-mark.sh`, `dailies-index.py`: in-memory secret scrubber, scrubbed chronicle logger, and nightly dailies compiler (`--harvest --render-casts`).

Video captures and harvested logs write to `captures/` (gitignored; never committed). Quarantined sensitive clips (if `--sensitive-mode quarantine` is enabled) write to `~/.repose/neon-quarantine/` (`0700`, blocked from `/workspace` File Viewer).

### 5. Register Triggers
Replace `America/New_York` with your timezone and run from your laptop:

```bash
repose triggers add standup --every 'daily 08:00 America/New_York' --start --catch-up --timeout 90m \
  -p '08:00 Standup. Read AGENTS.md and memory/INDEX.md. Check your Kaneo board and workers, decide today'\''s priorities, and move the startup forward.'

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
