---
name: documentary-capture
description: Three-layer documentary capture workflow for browser recordings, terminal/transcript archives, visual verification passes, and nightly dailies indexing.
---

# Documentary Capture (v1)

Capture crisp, watchable evidence of the 30-day run without slowing down execution or relying solely on `/workspace`.

## Three Layers

1. **Browser (1080p passive capture):**
   - `scripts/capture/browser-recorder.sh` watches `DISPLAY=:99` and records `1920x1080` MP4 clips to `captures/browser/` whenever browser activity occurs, stopping after 20s idle.
   - Run Chromium at 1080p with ~125% zoom so UI text stays readable on video.
   - Never commit `captures/` to git (may contain sensitive form fields that require blurring in post).

2. **Terminal & Infra (silent data + visual verification):**
   - Wrap interactive shells with `scripts/capture/session-wrap.sh` (`asciinema`) to write tiny `.cast` files under `captures/terminal/`, and retain native agent JSONL transcripts.
   - Do not force CLI/API setup into the browser. After completing any infra or deploy milestone (Coolify, Kaneo, Cloudflare DNS/Email Routing, Resend, staging/prod deploy), run a **Visual Verification Pass**: open the live UI in Chromium, verify the healthy/green state, and save a key screenshot to `content/assets/YYYY-MM-DD/`.

3. **Chronicle & Nightly Dailies:**
   - Tag major beats via `scripts/capture/clip-mark.sh "<category>" "<note>"`.
   - At `20:00` retro, run `python3 scripts/capture/dailies-index.py` to compile `content/dailies/YYYY-MM-DD.md` linking that day's beats, `skills/` git commits, browser clips, and `.cast` files.
