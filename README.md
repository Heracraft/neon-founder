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

### 4. Capture Setup (v2, see `skills/documentary-capture/SKILL.md`)
Uses stock Repose Ubuntu 24.04 tools (`python3`, `PIL`, `numpy`, `ffmpeg`, `ffprobe`, `jq`). Verify Day 0 health with `python3 scripts/capture/doctor.py` and install persistent user systemd units with `scripts/capture/install-systemd.sh`:
- `scripts/capture/browser-recorder.py` (`browser-recorder.sh`): passive CDP-first crash-safe 1080p fragmented-MP4 daemon on `127.0.0.1:9225` with spinner filtering, resize survival, disk cap, and sensitive-screen pause/quarantine.
- `scripts/capture/visual-verify.py`: native `1920x1080` retina (`1536x864 @ 1.25x`) screenshot helper for self-hosted/public UIs with CAPTCHA & sensitive-form guard.
- `scripts/capture/harvest-sessions.py`: universal agent transcript + Repose trigger run harvester (works across `repose triggers`, `/workspace`, and `tmux` with zero `asciinema` dependency).
- `scripts/capture/ingest-fleet.py`: metadata-only Kaneo, Coolify, and Worker VM timeline unifier.
- `scripts/capture/render-terminal-clip.py`: deterministic `1920x1080` studio terminal & ops-HUD replay renderer for CLI/API infra beats.
- `scripts/capture/secret_scrub.py`: in-memory `/run/repose/secrets/*`, Luhn card, token, and URL query scrubber.
- `scripts/capture/clip-mark.sh`: appends secret-scrubbed timestamped beats to `content/chronicle.jsonl`.
- `scripts/capture/dailies-index.py`: harvests sessions/fleet and compiles `content/dailies/YYYY-MM-DD.md` nightly with disk & opsec health.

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
  -p '20:00 Evening retro. Read AGENTS.md and memory/INDEX.md. Distill today'\''s lessons, update skills only where evidence warrants it, write a 1-page Producer'\''s Brief in content/YYYY-MM-DD.md, run python3 scripts/capture/dailies-index.py --harvest, commit, and notify the human.'

repose triggers add garden --every 'daily 03:00 America/New_York' --start --timeout 45m \
  -p '03:00 Nightly memory gardening. Run the memory-gardener skill and commit.'
```

### 6. Kick Off Day 1
```bash
repose triggers fire standup
```
