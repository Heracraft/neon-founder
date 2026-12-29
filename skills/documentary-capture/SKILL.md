---
name: documentary-capture
description: Crash-safe, secret-scrubbed documentary video capture for Repose microVMs: passive CDP 1080p browser MP4 recording, automatic tmux/asciinema real terminal recording rendered to 1080p MP4 via agg + ffmpeg, retina visual verification, fleet ingestion, and nightly dailies indexing.
---

# Documentary Capture

Capture real 1080p browser and terminal video across the 14-day run without interfering with Playwright clicks, Repose's 10-minute browser idle shutdown, or VM pause/freeze.

## Day-0 Setup
1. Install real terminal capture and rendering tools once (`asciinema` via apt + `agg` static binary in `~/.local/bin`, both persisted across Repose base updates, supporting `x86_64` and `aarch64`):
   ```bash
   scripts/capture/install-deps.sh
   ```
2. Install persistent user systemd units and automatic `tmux` pane hooks:
   ```bash
   scripts/capture/install-systemd.sh
   systemctl --user enable --now neon-browser-capture.service neon-session-harvest.timer
   ```
3. Run `python3 scripts/capture/doctor.py` to confirm all dependencies, hooks, and disk headroom pass.

## Four Layers

1. **Real 1080p Browser Video (`scripts/capture/browser-recorder.py`):**
   - Watches Chromium CDP on `127.0.0.1:9225` passively via `/proc/net/tcp` (never touches `9224`, so sleeping browsers stay asleep).
   - Uses browser-level `Target.setAutoAttach` (`flatten: true`) and `Page.startScreencast` (`everyNthFrame=1`, `24fps`) piped into crash-safe constant-frame-rate (`24fps` CFR) fragmented 1080p H.264 MP4 (`captures/browser/*.mp4`), surviving `SIGKILL`, VM freeze, and live `SetDesktopSize` resizes.
   - Uses a localized spinner/clock detector (`<1.5%` repeating bbox) paired with a 2-second motion-burst latch so typing, hovers, and smooth scrolling stay silky smooth while idle CSS spinners still trigger `Page.stopScreencast` after 15s idle (zero dormant CDP bytes).
   - Auto-rotates segments at 180s / 35 MiB (under `/workspace`'s 50 MiB cap) and enforces `CAPTURE_MAX_GB=8.0` plus a `3 GB` free-disk floor.
   - **Opsec default (`--sensitive-mode pause`):** Pauses on sensitive domains (`privacy.com`, `mercury.com`, `wise.com`, `revolut.com`, `cash.app`, `stripe.com`, `dash.cloudflare.com`, `polar.sh`, `resend.com`, `console.apify.com`, `accounts.google.com`, `/checkout`, `/billing`, `/secrets`, `/env`, `/keys`, `/login`) and password/card DOM inputs. Use `--sensitive-mode quarantine` only if you want sensitive clips stored in `~/.repose/neon-quarantine/` (`0700`, blocked from `/workspace`) for manual post-blurring via `repose cp`.

2. **Real 1080p Terminal Video (`tmux-cast-recorder.py` + `asciinema` + `render-cast.py`):**
   - **Automatic `tmux` recording (`scripts/capture/install-tmux-hooks.sh`):** Global `tmux` hooks attach `pipe-pane -o` to every new `tmux` session, window, and split. `tmux-cast-recorder.py` streams real PTY output (colors, TUI layout, typing, diffs) into standard asciinema v2 `.cast` files under `captures/casts/YYYY-MM-DD/`, scrubbing `/run/repose/secrets/*`, Luhn cards, API tokens, and query tokens both live and on close with zero idle CPU. *(Interactive triggers run as Repose Workspace threads, which are archived by `harvest-sessions.py` and viewable directly in Workspace.)*
   - **Manual shells (`scripts/capture/session-wrap.sh`):** Wraps interactive commands with `asciinema rec --idle-time-limit 2`, scrubs secrets on exit, and accepts `--render` to produce an `.mp4` immediately.
   - **Render `.cast` to studio 1080p MP4 (`scripts/capture/render-cast.py`):** Runs a final secret-scrub pass, rasterizes real terminal frames with `agg` using `JetBrains Mono` and the curated `studio-dark` obsidian palette (auto-fitting native DPI geometry for scrolling CLI streams while preserving exact grid dimensions on full-screen TUIs), composites the recording inside a floating 1080p rounded terminal window frame, and encodes a `1920x1080` 30fps H.264 `.mp4` via `ffmpeg`:
     ```bash
     python3 scripts/capture/render-cast.py --date $(date +%F)
     ```

3. **Edit-Log Harvesting & Visual Verification:**
   - **Multi-machine timeline (`scripts/capture/ingest-fleet.py`):** Optionally pulls metadata-only updates from other Repose machines or configured ops dashboards (never copying app source code) into `captures/fleet/YYYY-MM-DD.jsonl` for the nightly edit index.
   - **Transcript archive (`scripts/capture/harvest-sessions.py`):** Archives trigger runs (before the 20-run ring buffer evicts them) and native agent transcripts into `captures/sessions/YYYY-MM-DD.jsonl` as a searchable producer paper-edit index.
   - **Selective retina screenshots (`scripts/capture/visual-verify.py`):** Snaps native `1920x1080` retina PNGs (`1536x864 @ 1.25x`) of CAPTCHA-free public or internal web UIs (live builds, dashboards, tools you stand up) into `content/assets/YYYY-MM-DD/` while refusing sensitive forms and CAPTCHAs.

4. **Chronicle & Nightly Dailies:**
   - Log story beats via `scripts/capture/clip-mark.sh [--source founder|worker|ops|deploy] [--media path] "<category>" "<note>"` (all fields auto-scrubbed before writing `content/chronicle.jsonl`).
   - At `20:00` retro, run `python3 scripts/capture/dailies-index.py --harvest --render-casts` to harvest sessions/fleet, batch-render today's `.cast` recordings to 1080p `.mp4`, verify disk headroom, and compile `content/dailies/YYYY-MM-DD.md`.
   - Never commit `captures/` to git. Offload finished clips from the laptop with `repose cp <slug>:/home/dev/neon-founder/captures/ .` and reclaim space with `sudo fstrim /home/dev`.
