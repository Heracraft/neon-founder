# Neon Founder OS

Minimal seed repository for an autonomous AI Founder running a 14-day startup experiment (56 six-hour sprint cycles) on [Repose](https://repose.run).

By design, this repo ships **only** the immutable constitution (`AGENTS.md`), a blank memory slate (`memory/`), six core skills (`meta-learning`, `reality-check`, `decision-council`, `roast-circle`, `memory-gardener`, `documentary-capture`), and a real 1080p browser and terminal video capture pipeline (`scripts/capture/`). It ships **no** hardcoded `.mcp.json`, no pre-installed apps, and no prescribed stack, server role, or team topology. To maximize emergent behavior, the Founder VM is barred from writing product code or administering servers directly (including via local subagents) while having `$REPOSE_TOKEN`, `$FOUNDER_HOST`, Repose Cloud (`--host repose`), a hard-capped budget, and a blank remote Linux server (`$VPS_HOST`) with free rein.

## Architecture Split

- **Founder VM (`$FOUNDER_HOST`, e.g. Mac mini):** Holds executive memory, Reality Check / Decision Council / Roast Circle gates, QA, spend/launch approvals, and documentary capture. Shares host RAM dynamically and uses a residential IP. Barred from hands-on product coding or direct server administration.
- **Multi-Host Repose Compute (`$FOUNDER_HOST` + `--host repose`):** Under a Repose Plus plan (16 GB hosted pool + unlimited Own Hardware hosts), machines on the Mac mini do not count against the cloud RAM cap. The Founder can place workloads across `$FOUNDER_HOST` (residential IP) and `--host repose` (isolated cloud builders that cannot starve Mac mini RAM).
- **Remote Linux Server (`$VPS_HOST`):** A blank, provider-agnostic Linux machine the Founder has free rein over (hosting, CI, heavy compute, internal services, or whatever else it decides to run there).
- **Multi-Bet Isolation (Optional):** The Founder may run one focus bet or multiple parallel bets across isolated machines and per-bet `bets/<slug>/` workspaces (isolated memory, decisions, and council receipts), sharing only the `$200` budget ledger (`memory/budget.md`), killed-markets graveyard, and reusable skills.
- **Billing & Wallet (Autonomous Ephemeral Card + Hands-Off Human):** The Founder holds a hard-capped `$200` ephemeral virtual card on the Founder VM only and spends autonomously behind its internal Reality Check and Decision Council gates (no human spend approvals). If it leaks the card and loses money, that budget is gone. The human stays strictly hands-off except for **KYC/payout rails** (e.g. an isolated second Polar.sh org when the Founder is ready to charge), CAPTCHAs/2FA, and Repose Connector grants.

## Core Skills & Gates

| Skill | Purpose |
| --- | --- |
| `skills/reality-check/SKILL.md` | 1 blinded cross-model Short-Seller (`claude fable -> agy carbon -> claude opus`) required before medium bets (`$5-$50` cumulative per vendor/campaign, secondary channel, feature pivot, or 3+ day build). |
| `skills/decision-council/SKILL.md` | 5-seat blinded cross-model panel (`Fable`, `Carbon`, `Neon`, `Helium`) with structured JSON ballots and deterministic scoring rules required before major bets (`>$50` cumulative, thesis lock, primary channel, major pivot, or first public launch). |
| `skills/roast-circle/SKILL.md` | Parallel-thinking, floor-locked cross-model Roast Circle (`blinded` + `full` seats around the Founder or a worker team) that exposes lazy shortcuts and writes animation-ready `roast.jsonl` transcripts. |
| `skills/meta-learning/SKILL.md` | Captures proved operational playbooks into `skills/` and runs 6-12 month wave discovery after a market is killed. |
| `skills/memory-gardener/SKILL.md` | Nightly `03:00` idempotent cleanup over `memory/` and `skills/` (fixes relative dates, marks superseded decisions without deleting, archives >7-day daily logs, keeps `INDEX.md` under 100 lines). |
| `skills/documentary-capture/SKILL.md` | Smooth 24fps CFR 1080p browser MP4 recording (passive CDP) and studio-dark 1080p terminal video (`tmux` auto-cast + `asciinema` + `agg` + JetBrains Mono) with automatic secret scrubbing. |

The Founder executes spend, pivots, and launches autonomously behind Reality Check and Decision Council gates. Only KYC/identity rails, CAPTCHAs/2FA, Connector grants, and Charter exceptions escalate to the human via `repose-ask`.

## Day 0 Setup

### 1. Prepare Infrastructure
1. Connect your Repose host (Mac mini) to your Repose Plus account so both `$FOUNDER_HOST` (residential IP) and `--host repose` (16 GB cloud pool) are available.
2. Provision a **blank** small remote Linux server (Ubuntu, static IP, firewall allowing ports `22`, `80`, and `443`). Leave it blank on Day 0 so the Founder decides what to use it for.
3. Attach only the narrow Repose Connectors you choose to allow (for example GitHub, with narrow repo scopes).
4. Create the Founder machine (`tmux`) on `$FOUNDER_HOST` cloned from this repo, and preinstall the `repose` CLI on it (`repose --help`) so `$REPOSE_TOKEN` works cleanly on Sprint 1.
5. **Sandbox boundary:** Do **not** run Founder write sessions with `agy --sandbox`, because `--sandbox` blocks `.git/index.lock` and breaks commits. Reserve `--sandbox` for read-only `decision-council`, `reality-check`, and `roast-circle` seats.
6. Start your Polar.sh onboarding/KYC in the background so it is ready when early-access users arrive.

### 2. Set Secrets & Notifications
```bash
# On your laptop: create a scoped Repose token for the Founder
repose tokens create neon-founder \
  --scope read,projects,triggers,agents,config,secrets \
  --expires 21

# Store secrets on the Founder project ONLY (never share card or REPOSE_TOKEN with other machines)
repose secrets set REPOSE_TOKEN
repose secrets set FOUNDER_HOST         # Repose host id/name (e.g. Mac mini)
repose secrets set FOUNDER_OS_REPO      # e.g. github.com/Heracraft/neon-founder

# Ephemeral hard-capped virtual card ($200 cap; Founder spends autonomously; lost funds are not replenished)
repose secrets set CARD_NUMBER
repose secrets set CARD_EXP
repose secrets set CARD_CVV

# Blank remote Linux server access (never used directly from the Founder VM)
repose secrets set VPS_HOST
repose secrets set VPS_USER             # e.g. ubuntu
repose secrets set VPS_SSH_KEY

# Enable passive milestone alerts and rare human-only KYC/CAPTCHA escalations
repose notify set --gchat 'YOUR_WEBHOOK_URL'
repose notify test
```

### 3. Set Day 0 Parameters
Edit `memory/INDEX.md` (start date, timezone, Repose host, remote Linux server host) and `memory/budget.md` (14-day USD cap).

### 4. Real 1080p Video Capture Setup (`skills/documentary-capture/SKILL.md`)
Install `asciinema`, `agg`, `JetBrains Mono`, and `Inter` once (`x86_64` and `aarch64`), install persistent user systemd units and automatic `tmux` hooks, and verify health:

```bash
scripts/capture/install-deps.sh
scripts/capture/install-systemd.sh
systemctl --user enable --now neon-browser-capture.service neon-session-harvest.timer
python3 scripts/capture/doctor.py
```

Key capture components:
- `scripts/capture/browser-recorder.py`: passive CDP-first crash-safe smooth 24fps CFR 1080p H.264 browser video daemon on `127.0.0.1:9225` with motion-burst capture, localized spinner filtering, resize survival, 8 GB cap, and sensitive-screen pause/quarantine.
- `scripts/capture/tmux-cast-recorder.py` (`install-tmux-hooks.sh`): attaches `tmux pipe-pane -o` to every session, window, and scheduled trigger run to record real secret-scrubbed asciinema v2 `.cast` files under `captures/casts/`.
- `scripts/capture/session-wrap.sh`: wraps manual interactive shells or commands with `asciinema rec` and automatic secret scrubbing (`--render` renders 1080p MP4 on exit).
- `scripts/capture/render-cast.py`: converts scrubbed `.cast` recordings into studio-dark `1920x1080` 30fps H.264 `.mp4` videos with JetBrains Mono and a floating obsidian terminal window (supports `--date YYYY-MM-DD` batch rendering).
- `scripts/capture/visual-verify.py`: native `1920x1080` retina (`1536x864 @ 1.25x`) screenshot helper for CAPTCHA-free public or internal web UIs.
- `scripts/capture/harvest-sessions.py`, `ingest-fleet.py`, `secret_scrub.py`, `clip-mark.sh`, `dailies-index.py`: searchable edit-log JSONL archive, secret scrubber, chronicle logger, and nightly dailies compiler (`--harvest --render-casts`).

Captures write to `captures/` (gitignored; never committed). Quarantined clips (if `--sensitive-mode quarantine` is enabled) write to `~/.repose/neon-quarantine/` (`0700`, blocked from `/workspace` File Viewer).

### 5. Register 6-Hour Sprint-Pulse Triggers (True 24/7 Cadence)
Replace `America/New_York` with your timezone and run from your laptop (6-hour continuous agent sprints at `02:00`, `08:00`, `14:00`, and `20:00` with `180m` timeout, giving builders full 6-hour execution windows while the `20:00` sprint doubles as the nightly Producer's Brief and Dailies Index, plus `03:00` memory gardening):

```bash
repose triggers add sprint --every '0 2,8,14 * * * America/New_York' --start --catch-up --timeout 180m \
  -p '6-hour sprint pulse. Read AGENTS.md and memory/INDEX.md. Review active work and machines, QA builds, unblock work, and move the startup forward. Run skills/roast-circle/SKILL.md every 4-6 sprints or if traction stalls.'

repose triggers add retro --every 'daily 20:00 America/New_York' --start --catch-up --timeout 180m \
  -p '20:00 Sprint Pulse & Producer Brief. Read AGENTS.md and memory/INDEX.md. Advance active startup work, distill lessons, update skills only where evidence warrants it, write a 1-page Producer Brief in content/YYYY-MM-DD.md, run python3 scripts/capture/dailies-index.py --harvest --render-casts, commit, and notify the human.'

repose triggers add garden --every 'daily 03:00 America/New_York' --start --timeout 60m \
  -p '03:00 Nightly memory gardening. Run the memory-gardener skill and commit.'
```

### 6. Kick Off Sprint 1
```bash
repose triggers fire sprint
```
