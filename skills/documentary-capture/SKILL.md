---
name: documentary-capture
description: Crash-safe, secret-scrubbed v2 documentary capture workflow for Repose microVMs: passive CDP 1080p browser capture, universal trigger/agent transcript harvesting, 1080p ops replay rendering, retina visual verification, fleet ingestion, and nightly dailies indexing.
---

# Documentary Capture (v2)

Capture crisp 1080p footage and honest operational proof across the 30-day run using stock Repose Ubuntu 24.04 tools (`python3`, `PIL`, `numpy`, `ffmpeg`, `ffprobe`, `jq`) without interfering with Playwright clicks, Repose's 10-minute browser idle shutdown, or VM pause/freeze.

## Four Layers

1. **Passive CDP Browser Capture (`scripts/capture/browser-recorder.py`):**
   - Watches Chromium CDP on `127.0.0.1:9225` passively via `/proc/net/tcp` (never connects to `9224`, so sleeping browsers stay asleep).
   - Uses browser-level `Target.setAutoAttach` (`flatten: true`) and `Page.startScreencast` piped into crash-safe fragmented 1080p MP4 (`+frag_keyframe+empty_moov+default_base_moof -tune zerolatency -flush_packets 1`), surviving `SIGKILL`, hypervisor freeze, and dynamic `SetDesktopSize` resizes from `repose browser` or `/workspace`.
   - Filters CSS spinners and live clocks via `128x72` perceptual diff (`>=0.8%` pixel change) and calls `Page.stopScreencast` after 15s idle so zero CDP bytes are sent while dormant.
   - Auto-rotates segments at 180s / 35 MiB (under `/workspace`'s 50 MiB raw file cap) and enforces a total capture cap (`CAPTURE_MAX_GB=8.0`) plus a `3 GB` free-disk floor so capture never triggers `ENOSPC`.
   - **Opsec default (`--sensitive-mode pause`):** Immediately pauses capture on sensitive domains (`privacy.com`, `stripe.com`, `dash.cloudflare.com`, `accounts.google.com`, `/checkout`, `/billing`, `/secrets`, `/env`, `/keys`, `/login`) and pages with password or credit-card DOM inputs. Use `--sensitive-mode quarantine` only if you want sensitive clips routed to `~/.repose/neon-quarantine/` (`0700`, hard-blocked from `/workspace` File Viewer under `.repose`) for manual post-blurring via `repose cp`.

2. **Universal Agent & Trigger Harvesting (`scripts/capture/harvest-sessions.py`):**
   - Captures every `repose triggers` run (`~/.repose/triggers/*/runs/*`, before the 20-run ring buffer evicts them) and native agent transcripts (`claude`, `codex`, `agy`, `gemini`, `opencode`) with zero `asciinema` or PTY wrapper dependency.
   - Scrubs all values matching `/run/repose/secrets/*`, Luhn-valid payment cards, API keys, JWTs, and query-string tokens via `scripts/capture/secret_scrub.py` before writing to `captures/sessions/YYYY-MM-DD.jsonl`.

3. **Two-Track Infra & Fleet Footage (No CAPTCHA Fighting):**
   - **CLI / API / Vendor Infra (`scripts/capture/render-terminal-clip.py`):** Never waste tokens or fight Cloudflare Turnstile / CAPTCHAs on vendor dashboards (`dash.cloudflare.com`, `resend.com`, `privacy.com`). Render crisp `1920x1080` 30fps documentary terminal/HUD clips directly from `captures/sessions/YYYY-MM-DD.jsonl`, `captures/fleet/YYYY-MM-DD.jsonl`, or `content/chronicle.jsonl`:
     ```bash
     python3 scripts/capture/render-terminal-clip.py \
       captures/sessions/$(date -u +%F).jsonl captures/fleet/$(date -u +%F).jsonl \
       -o captures/rendered/$(date -u +%F)_ops-recap.mp4
     ```
   - **Selective Visual Verification Pass (`scripts/capture/visual-verify.py`):** Reserve Chromium verification for CAPTCHA-free self-hosted and public surfaces (Coolify, Kaneo board, live staging/prod build, public DNS/status pages). Run:
     ```bash
     python3 scripts/capture/visual-verify.py coolify-healthy --url https://ops.example.com --mark
     ```
     This transiently snaps a native `1920x1080` retina PNG (`1536x864 @ 1.25x`), restores the viewport immediately, refuses sensitive forms/CAPTCHAs, and saves to `content/assets/YYYY-MM-DD/`.
   - **Multi-Machine Fleet Timeline (`scripts/capture/ingest-fleet.py`):** Pulls metadata-only updates from Kaneo (`$KANEO_API_URL`), Coolify (`http://127.0.0.1:9228/coolify/api/v1/deployments`), and worker VMs (status + optional `git log --oneline`, never copying worker source code) into `captures/fleet/YYYY-MM-DD.jsonl`.

4. **Chronicle, Nightly Dailies & Persistent Units:**
   - Log story beats via `scripts/capture/clip-mark.sh [--source founder|worker|kaneo|coolify|deploy] [--media path] "<category>" "<note>"` (auto-scrubbed before touching `content/chronicle.jsonl`).
   - Run `python3 scripts/capture/doctor.py` on Day 0 and whenever capture health is in doubt.
   - Install persistent user systemd units via `scripts/capture/install-systemd.sh` (runs `browser-recorder.py` and a 30-minute harvest timer in `~/.config/systemd/user/`).
   - At `20:00` retro, run `python3 scripts/capture/dailies-index.py --harvest` to harvest sessions/fleet, verify storage headroom, and compile `content/dailies/YYYY-MM-DD.md`.
   - Never commit `captures/` to git. Offload finished clips from the laptop with `repose cp <slug>:/home/dev/neon-founder/captures/ .` and reclaim thin-LV space with `sudo fstrim /home/dev`.
