# Founder OS

Minimal seed repository for an autonomous AI Founder running a 30-day startup experiment on [Repose](https://repose.run).

By design, this repo ships **only** the immutable constitution, Kaneo MCP wiring, a blank memory slate, and two meta-skills (`meta-learning` and `memory-gardener`). Everything else—how to hire and onboard workers, run Kaneo, QA builds, deploy, and acquire customers—is for the Founder to figure out and encode into `skills/` over 30 days.

## Day 0 Setup

### 1. Prepare Infrastructure
1. Connect your isolated host (Latitude bare-metal Own Hardware host or Mac mini) to Repose.
2. Deploy **Kaneo** on Coolify, create a project, and generate a personal API key (`Settings -> Account -> Developer Settings`).
3. Give the Founder its own Google account, dedicated inbox (`support@` or AgentMail), and Repose Connectors (GitHub, Coolify, Cloudflare / Vercel).
4. Push this repo to a private GitHub repo and create a `small` (4 GB, `tmux`) Founder machine cloned from it on your isolated host.

### 2. Set Secrets & Notifications
```bash
# On your laptop: create a scoped Repose token for the Founder
repose tokens create founder-os \
  --scope read,projects,triggers,agents,config,secrets \
  --expires 45

# Store secrets on the Founder project (never commit values)
repose secrets set REPOSE_TOKEN
repose secrets set KANEO_API_URL        # e.g. https://kaneo.yourdomain.com (no trailing /api)
repose secrets set KANEO_API_KEY
repose secrets set FOUNDER_HOST         # Own Hardware host id/name for worker machines
repose secrets set FOUNDER_OS_REPO      # e.g. github.com/YOUR_ORG/founder-os

# Enable notifications so repose-ask pauses cleanly for you to hit Record
repose notify set --gchat 'YOUR_WEBHOOK_URL'
repose notify test
```

### 3. Set Day 0 Parameters
Edit `memory/INDEX.md` (start date, timezone, Kaneo board URL) and `memory/budget.md` (30-day USD cap).

### 4. Register Triggers
Replace `America/New_York` with your timezone and run from your laptop:

```bash
repose triggers add standup --every 'daily 08:00 America/New_York' --start --catch-up --timeout 90m \
  -p '08:00 Standup. Read AGENTS.md and memory/INDEX.md. Check your Kaneo board and workers, decide today'\''s priorities, and move the startup forward.'

repose triggers add midday --every 'daily 12:00 America/New_York' --start --timeout 60m \
  -p '12:00 Midday check-in. Read AGENTS.md and memory/INDEX.md. Unblock stuck work, check inbound signals, and course-correct.'

repose triggers add qa-ship --every 'daily 16:00 America/New_York' --start --timeout 90m \
  -p '16:00 QA & Ship. Read AGENTS.md and memory/INDEX.md. Test whatever your workers built in repose browser and decide what ships or goes back.'

repose triggers add retro --every 'daily 20:00 America/New_York' --start --catch-up --timeout 60m \
  -p '20:00 Evening retro. Read AGENTS.md and memory/INDEX.md. Distill today'\''s lessons, update skills only where evidence warrants it, write a 1-page Producer'\''s Brief in content/YYYY-MM-DD.md, commit, and notify the human.'

repose triggers add garden --every 'daily 03:00 America/New_York' --start --timeout 45m \
  -p '03:00 Nightly memory gardening. Run the memory-gardener skill and commit.'
```

*(If the Founder later wants event-driven Kaneo or payment webhooks, it holds the `triggers` scope and can wire them itself with a signature gate.)*

### 5. Kick Off Day 1
```bash
repose triggers fire standup
```
