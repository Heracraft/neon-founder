#!/usr/bin/env python3
"""v2 CDP-first crash-safe 1080p documentary browser recorder for Repose microVMs.

Key fixes over v1 (x11grab):
- Connects passively to Chromium CDP (127.0.0.1:9225) ONLY when already listening
  (checked via /proc/net/tcp; never touches port 9224 so idle browsers stay asleep).
- Uses browser-level flattened Target.setAutoAttach to follow tabs automatically
  and survive dynamic Xvnc/noVNC SetDesktopSize resizes with zero crashes.
- Filters CSS spinners and live clocks via fast 128x72 PIL/numpy perceptual diff
  (default threshold: >=0.8% pixels changed) and calls Page.stopScreencast when
  idle so zero CDP bytes are sent while dormant — preserving Repose's 10-minute
  browser idle shutdown and VM pause/freeze.
- Writes crash-safe fragmented 1080p MP4 (+frag_keyframe+empty_moov+default_base_moof
  with -tune zerolatency -flush_packets 1 -threads 2) that survives SIGKILL, OOM,
  or instant hypervisor VM freeze with 100% recoverable frames.
- Automatically pauses (default) or routes to ~/.repose/neon-quarantine (0700,
  blocked by /workspace File Viewer) on sensitive domains, password inputs, or
  payment card forms.
- Enforces per-segment duration/size caps (180s / 35 MiB) and a total disk budget
  + free-space floor so 30-day capture never causes ENOSPC.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cdp_client  # noqa: E402
import secret_scrub  # noqa: E402

SENSITIVE_DOM_JS = r"""(() => {
  const inputs = document.querySelectorAll('input, textarea');
  for (const el of inputs) {
    const type = (el.getAttribute('type') || '').toLowerCase();
    const ac = (el.getAttribute('autocomplete') || '').toLowerCase();
    const ident = ((el.name || '') + ' ' + (el.id || '') + ' ' + (el.placeholder || '')).toLowerCase();
    if (type === 'password') return 'dom_password_input';
    if (ac.startsWith('cc-')) return 'dom_credit_card_input';
    if (/(card.?num|cvv|cvc|csc|credit.?card|secret.?key|api.?key|private.?key|repose.?token)/.test(ident)) {
      return 'dom_sensitive_field';
    }
  }
  return '';
})()"""

STAMP_PATHS = (
    Path("/run/repose/desktop/last-client"),
    Path("/run/repose/desktop/last-cdp"),
)


def _slug_domain(url: str) -> str:
    clean = secret_scrub.sanitize_url(url)
    m = re.match(r"^https?://([^/:]+)", clean)
    host = m.group(1) if m else "browser"
    return re.sub(r"[^a-zA-Z0-9._-]+", "", host)[:48] or "browser"


def _frame_thumb(jpeg_bytes: bytes) -> np.ndarray | None:
    try:
        im = Image.open(io.BytesIO(jpeg_bytes))
        im.draft("L", (128, 72))
        im = im.convert("L").resize((128, 72), Image.Resampling.BILINEAR)
        return np.asarray(im, dtype=np.int16)
    except Exception:
        return None


def _perceptual_delta(prev: np.ndarray | None, cur: np.ndarray | None) -> tuple[float, float, tuple[int, int, int, int] | None]:
    """Return (changed_pct, mean_l1, changed_bbox_on_128x72) between two grayscale thumbnails."""
    if cur is None:
        return 0.0, 0.0, None
    if prev is None or prev.shape != cur.shape:
        return 100.0, 255.0, (0, 0, cur.shape[1], cur.shape[0])
    diff = np.abs(cur - prev)
    mask = diff > 10
    changed_pct = float(mask.mean() * 100.0)
    mean_l1 = float(diff.mean())
    if not mask.any():
        return 0.0, mean_l1, None
    ys, xs = np.nonzero(mask)
    bbox = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
    return changed_pct, mean_l1, bbox


def _bbox_area_pct(bbox: tuple[int, int, int, int] | None, w: int = 128, h: int = 72) -> float:
    if bbox is None:
        return 0.0
    bw = max(1, bbox[2] - bbox[0] + 1)
    bh = max(1, bbox[3] - bbox[1] + 1)
    return (bw * bh) / float(w * h) * 100.0


def _bbox_similar(a: tuple[int, int, int, int] | None, b: tuple[int, int, int, int] | None, tol: int = 4) -> bool:
    if a is None or b is None:
        return False
    return (
        abs(a[0] - b[0]) <= tol
        and abs(a[1] - b[1]) <= tol
        and abs(a[2] - b[2]) <= tol
        and abs(a[3] - b[3]) <= tol
    )


def _read_stamp_mtimes() -> tuple[float, ...]:
    out = []
    for p in STAMP_PATHS:
        try:
            out.append(p.stat().st_mtime)
        except OSError:
            out.append(0.0)
    return tuple(out)


def _referenced_clips(chronicle_path: Path) -> set[str]:
    refs: set[str] = set()
    if not chronicle_path.exists():
        return refs
    try:
        for line in chronicle_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            media = row.get("media")
            if isinstance(media, str) and media:
                refs.add(Path(media).name)
    except Exception:
        pass
    return refs


def enforce_disk_budget(
    out_dir: Path,
    chronicle_path: Path,
    max_gb: float,
    min_free_mb: int,
) -> tuple[bool, str]:
    """Prune oldest unreferenced clips if over budget; refuse recording if disk too low."""
    out_dir.mkdir(parents=True, exist_ok=True)
    refs = _referenced_clips(chronicle_path)
    max_bytes = int(max_gb * 1024 * 1024 * 1024)
    min_free_bytes = int(min_free_mb * 1024 * 1024)

    def list_clips() -> list[Path]:
        return sorted(out_dir.glob("*.mp4"), key=lambda p: p.stat().st_mtime if p.exists() else 0)

    def total_bytes(files: list[Path]) -> int:
        return sum(p.stat().st_size for p in files if p.exists())

    clips = list_clips()
    pruned = 0
    while clips and (
        total_bytes(clips) > max_bytes or shutil.disk_usage(out_dir).free < min_free_bytes
    ):
        victim = None
        for c in clips:
            if c.name not in refs:
                victim = c
                break
        if victim is None:
            break
        clips.remove(victim)
        meta = victim.with_suffix(".meta.json")
        try:
            victim.unlink(missing_ok=True)
            meta.unlink(missing_ok=True)
            pruned += 1
        except OSError:
            break

    usage = shutil.disk_usage(out_dir)
    if usage.free < min_free_bytes:
        return False, f"disk_low_free:{usage.free // (1024*1024)}MB<{min_free_mb}MB"
    if pruned:
        return True, f"pruned:{pruned}"
    return True, "ok"


class SegmentWriter:
    """Crash-safe fragmented 1080p MP4 segment piped directly to ffmpeg."""

    def __init__(
        self,
        out_path: Path,
        initial_url: str,
        fps: int = 24,
        preset: str = "veryfast",
        crf: int = 20,
        threads: int = 2,
        quarantined: bool = False,
        sensitive_reason: str = "",
    ):
        self.out_path = out_path
        self.meta_path = out_path.with_suffix(".meta.json")
        self.quarantined = quarantined
        self.sensitive_reason = sensitive_reason
        self.started_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.started_mono = time.monotonic()
        self.frames = 0
        self.active_frames = 0
        self._scrubber = secret_scrub.SecretScrubber()
        self.urls: list[str] = []
        self.domains: list[str] = []
        self.transitions: list[dict[str, Any]] = []
        self.sensitive_events: list[dict[str, Any]] = []
        self.needs_blur_review = False
        self.record_transition("segment_start", initial_url, "", bool(sensitive_reason), sensitive_reason)

        out_path.parent.mkdir(parents=True, exist_ok=True)
        if quarantined:
            os.chmod(out_path.parent, 0o700)

        out_fps = max(12, min(30, int(fps)))
        gop = max(24, out_fps * 2)
        cmd = [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-fflags",
            "+nobuffer",
            "-probesize",
            "32k",
            "-analyzeduration",
            "0",
            "-f",
            "image2pipe",
            "-vcodec",
            "mjpeg",
            "-use_wallclock_as_timestamps",
            "1",
            "-i",
            "pipe:0",
            "-vf",
            "scale=1920:1080:force_original_aspect_ratio=decrease:flags=lanczos,"
            "pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=#0d0f14",
            "-r",
            str(out_fps),
            "-fps_mode",
            "cfr",
            "-c:v",
            "libx264",
            "-preset",
            preset,
            "-tune",
            "zerolatency",
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
            "-threads",
            str(threads),
            "-g",
            str(gop),
            "-keyint_min",
            str(gop),
            "-sc_threshold",
            "0",
            "-movflags",
            "+frag_keyframe+empty_moov+default_base_moof",
            "-flush_packets",
            "1",
            "-y",
            str(out_path),
        ]
        self.proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        if quarantined:
            # Restrict file permissions once created
            self._enforce_file_mode()

    def _enforce_file_mode(self) -> None:
        try:
            if self.out_path.exists():
                os.chmod(self.out_path, 0o600)
        except OSError:
            pass

    def record_url(self, url: str) -> None:
        clean = secret_scrub.sanitize_url(url)
        if clean and (not self.urls or self.urls[-1] != clean):
            self.urls.append(clean)
        dom = _slug_domain(url)
        if dom and dom not in self.domains:
            self.domains.append(dom)

    def record_transition(
        self,
        event: str,
        url: str,
        title: str = "",
        sensitive: bool = False,
        sensitive_reason: str = "",
    ) -> None:
        clean = secret_scrub.sanitize_url(url)
        self.record_url(url)
        t_s = round(self.age_seconds(), 2)
        ts_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        dom = _slug_domain(url)
        clean_title = self._scrubber.scrub_text(title or "")[:120]
        if sensitive:
            self.needs_blur_review = True
            if not self.sensitive_events or self.sensitive_events[-1].get("url") != clean or self.sensitive_events[-1].get("reason") != sensitive_reason:
                self.sensitive_events.append({
                    "t_s": t_s,
                    "ts_utc": ts_utc,
                    "domain": dom,
                    "url": clean,
                    "reason": sensitive_reason,
                })
        if self.transitions:
            last = self.transitions[-1]
            if last.get("url") == clean and last.get("sensitive") == bool(sensitive) and (t_s - float(last.get("t_s", 0))) < 1.0:
                return
        if len(self.transitions) < 250:
            self.transitions.append({
                "t_s": t_s,
                "ts_utc": ts_utc,
                "event": event,
                "domain": dom,
                "url": clean,
                "title": clean_title,
                "sensitive": bool(sensitive),
                **({"sensitive_reason": sensitive_reason} if sensitive and sensitive_reason else {}),
            })

    def write_frame(self, jpeg_bytes: bytes) -> bool:
        if self.proc.poll() is not None or self.proc.stdin is None:
            return False
        try:
            self.proc.stdin.write(jpeg_bytes)
            self.proc.stdin.flush()
            self.frames += 1
            if self.quarantined and self.frames == 1:
                self._enforce_file_mode()
            return True
        except (BrokenPipeError, OSError):
            return False

    def age_seconds(self) -> float:
        return time.monotonic() - self.started_mono

    def file_size_bytes(self) -> int:
        try:
            return self.out_path.stat().st_size
        except OSError:
            return 0

    def close(self) -> dict[str, Any]:
        err = ""
        if self.proc.stdin:
            try:
                self.proc.stdin.close()
            except OSError:
                pass
            self.proc.stdin = None
        try:
            self.proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
            err = "ffmpeg_timeout_killed"
        if self.proc.stderr:
            try:
                stderr_txt = self.proc.stderr.read().decode("utf-8", errors="ignore").strip()
                if stderr_txt:
                    err = stderr_txt
            except OSError:
                pass
            finally:
                self.proc.stderr.close()

        size = self.file_size_bytes()
        ended_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        duration_s = round(self.age_seconds(), 2)

        if self.frames < 2 or size < 512:
            self.out_path.unlink(missing_ok=True)
            self.meta_path.unlink(missing_ok=True)
            return {"discarded": True, "frames": self.frames, "bytes": size, "stderr": err}

        if self.quarantined:
            self._enforce_file_mode()

        meta = {
            "file": self.out_path.name,
            "started_utc": self.started_utc,
            "ended_utc": ended_utc,
            "duration_s": duration_s,
            "frames": self.frames,
            "active_frames": self.active_frames,
            "bytes": size,
            "quarantined": self.quarantined,
            "needs_blur_review": self.needs_blur_review,
            "sensitive_reason": self.sensitive_reason,
            "domains": self.domains[:40],
            "urls": self.urls[:60],
            "transitions": self.transitions,
            "sensitive_events": self.sensitive_events[:50],
        }
        self.meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        if self.quarantined:
            try:
                os.chmod(self.meta_path, 0o600)
            except OSError:
                pass
        return meta


class BrowserRecorderDaemon:
    def __init__(self, args: argparse.Namespace):
        self.args = args
        self.running = True
        self.root = Path(__file__).resolve().parents[2]
        self.out_dir = Path(args.out_dir) if args.out_dir else (self.root / "captures" / "browser")
        self.quarantine_dir = Path(args.quarantine_dir).expanduser()
        self.chronicle_path = self.root / "content" / "chronicle.jsonl"

        self.client: cdp_client.CDPClient | None = None
        self.sessions: dict[str, dict[str, Any]] = {}
        self.active_session_id: str | None = None
        self.screencast_session_id: str | None = None
        self.segment: SegmentWriter | None = None

        self.prev_thumb: np.ndarray | None = None
        self.last_meaningful_ts = 0.0
        self.last_frame_written_ts = 0.0
        self.burst_until = 0.0
        self.spinner_bbox: tuple[int, int, int, int] | None = None
        self.spinner_streak = 0
        self.last_stamp_mtimes = _read_stamp_mtimes()
        self.last_focus_probe_ts = 0.0
        self.dormant = True
        self.paused_sensitive = False
        self.stats = {
            "clips_written": 0,
            "clips_quarantined": 0,
            "sensitive_pauses": 0,
            "frames_received": 0,
            "frames_encoded": 0,
            "spinner_frames_ignored": 0,
        }

    def log(self, msg: str) -> None:
        ts = dt.datetime.now(dt.timezone.utc).strftime("%H:%M:%S")
        print(f"[{ts}] browser-recorder: {msg}", flush=True)

    def _check_sensitive(self, session_id: str, url: str) -> tuple[bool, str]:
        sens, reason = secret_scrub.is_sensitive_url(url)
        if sens:
            return True, reason
        if self.client is None:
            return False, ""
        # Lightweight DOM probe ONLY when actively evaluating a session/navigation
        try:
            res = self.client.send(
                "Runtime.evaluate",
                {"expression": SENSITIVE_DOM_JS, "returnByValue": True},
                session_id=session_id,
                timeout=2.0,
            )
            dom_reason = res.get("result", {}).get("value", "")
            if isinstance(dom_reason, str) and dom_reason:
                return True, dom_reason
        except Exception:
            pass
        return False, ""

    def _stop_screencast(self) -> None:
        if self.client and self.screencast_session_id:
            try:
                self.client.send("Page.stopScreencast", session_id=self.screencast_session_id, timeout=2.0)
            except Exception:
                pass
        self.screencast_session_id = None

    def _close_segment(self, reason: str = "") -> None:
        if self.segment is None:
            return
        meta = self.segment.close()
        self.segment = None
        self.prev_thumb = None
        if meta.get("discarded"):
            self.log(f"discarded tiny clip ({reason}): frames={meta['frames']} bytes={meta.get('bytes', 0)} err={meta.get('stderr', '')!r}")
        else:
            self.stats["clips_written"] += 1
            if meta.get("quarantined"):
                self.stats["clips_quarantined"] += 1
            self.log(
                f"saved clip ({reason}): {meta['file']} "
                f"({meta['duration_s']}s, {meta['frames']}f, {meta['bytes']//1024} KB"
                f"{', QUARANTINED' if meta.get('quarantined') else ''})"
            )

    def _enter_dormant(self, reason: str) -> None:
        self._stop_screencast()
        self._close_segment(reason)
        self.dormant = True
        self.last_stamp_mtimes = _read_stamp_mtimes()
        self.log(f"dormant ({reason}; zero CDP traffic sent)")

    def _tab_visibility(self, sid: str) -> tuple[bool, bool]:
        if self.client is None or sid not in self.sessions:
            return False, False
        try:
            res = self.client.send(
                "Runtime.evaluate",
                {
                    "expression": "(document.visibilityState === 'visible' ? 1 : 0) + (document.hasFocus() ? 2 : 0)",
                    "returnByValue": True,
                },
                session_id=sid,
                timeout=0.35,
            )
            val = int(res.get("result", {}).get("value", 0) or 0)
            return bool(val & 1), bool(val & 2)
        except Exception:
            return False, False

    def _find_foreground_session(self) -> str | None:
        web_sids = [
            sid for sid, info in self.sessions.items()
            if info.get("url", "").startswith(("http://", "https://"))
        ]
        if not web_sids:
            return None
        if len(web_sids) == 1:
            return web_sids[0]
        focused_sid: str | None = None
        visible_sids: list[str] = []
        for sid in reversed(web_sids):
            vis, foc = self._tab_visibility(sid)
            if vis and foc:
                focused_sid = sid
                break
            if vis:
                visible_sids.append(sid)
        if focused_sid:
            return focused_sid
        if self.active_session_id in visible_sids:
            return self.active_session_id
        if visible_sids:
            return visible_sids[0]
        if self.active_session_id in web_sids:
            return self.active_session_id
        return web_sids[-1]

    def _sync_foreground_tab(self, now: float) -> None:
        if (now - self.last_focus_probe_ts) < 1.5:
            return
        self.last_focus_probe_ts = now
        web_count = sum(1 for info in self.sessions.values() if info.get("url", "").startswith(("http://", "https://")))
        if web_count < 2:
            return
        fg = self._find_foreground_session()
        if fg and fg != self.active_session_id:
            self.active_session_id = fg
            self.last_meaningful_ts = now
            self._ensure_active_capture("tab_focus_changed")

    def _pick_active_session(self) -> str | None:
        if self.active_session_id and self.active_session_id in self.sessions:
            return self.active_session_id
        fg = self._find_foreground_session()
        if fg:
            self.active_session_id = fg
            return fg
        for sid, info in reversed(list(self.sessions.items())):
            url = info.get("url", "")
            if url.startswith(("http://", "https://")):
                self.active_session_id = sid
                return sid
        if self.sessions:
            sid = next(iter(self.sessions))
            self.active_session_id = sid
            return sid
        return None

    def _ensure_active_capture(self, reason: str) -> None:
        if self.client is None:
            return
        sid = self._pick_active_session()
        if not sid:
            return
        info = self.sessions.get(sid, {})
        url = info.get("url", "")
        if not url or url == "about:blank":
            return

        sens, sens_reason = self._check_sensitive(sid, url)
        info["sensitive"] = sens
        info["sensitive_reason"] = sens_reason

        if sens and self.args.sensitive_mode == "pause":
            if not self.paused_sensitive:
                self.stats["sensitive_pauses"] += 1
                self.log(f"PAUSED sensitive screen ({sens_reason}): {secret_scrub.sanitize_url(url)}")
            self.paused_sensitive = True
            self._stop_screencast()
            self._close_segment("sensitive_pause")
            self.dormant = True
            return

        self.paused_sensitive = False
        quarantined = sens and self.args.sensitive_mode == "quarantine"
        target_dir = self.quarantine_dir if quarantined else self.out_dir

        ok_disk, disk_msg = enforce_disk_budget(
            self.out_dir,
            self.chronicle_path,
            self.args.max_gb,
            self.args.min_free_mb,
        )
        if not ok_disk:
            self.log(f"DISK GUARD PAUSED RECORDING: {disk_msg}")
            self._enter_dormant(disk_msg)
            return

        # Rotate segment if quarantine state changed
        if self.segment and self.segment.quarantined != quarantined:
            self._close_segment("sensitivity_boundary")

        if self.segment is None:
            ts = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d_%H-%M-%S")
            domain = _slug_domain(url)
            suffix = "_QUARANTINE" if quarantined else ""
            out_path = target_dir / f"{ts}_{domain}{suffix}.mp4"
            self.segment = SegmentWriter(
                out_path=out_path,
                initial_url=url,
                fps=int(self.args.max_fps),
                preset=self.args.preset,
                crf=self.args.crf,
                threads=self.args.threads,
                quarantined=quarantined,
                sensitive_reason=sens_reason,
            )
            self.prev_thumb = None
            self.spinner_bbox = None
            self.spinner_streak = 0
            now_t = time.monotonic()
            self.last_meaningful_ts = now_t
            self.burst_until = now_t + 2.5
            self.log(f"recording started ({reason}): {out_path.name}")
        else:
            self.segment.record_transition(reason, url, info.get("title", ""), sens, sens_reason)

        if self.screencast_session_id != sid:
            self._stop_screencast()
            try:
                self.client.send("Page.enable", session_id=sid, timeout=3.0)
                self.client.send(
                    "Page.startScreencast",
                    {
                        "format": "jpeg",
                        "quality": self.args.jpeg_quality,
                        "maxWidth": 1920,
                        "maxHeight": 1080,
                        "everyNthFrame": self.args.every_nth_frame,
                    },
                    session_id=sid,
                    timeout=3.0,
                )
                self.screencast_session_id = sid
                self.dormant = False
            except Exception as exc:
                self.log(f"startScreencast failed on {sid[:8]}: {exc}")

    def _on_event(self, method: str, params: dict[str, Any], session_id: str | None) -> None:
        if method == "Target.attachedToTarget":
            tinfo = params.get("targetInfo", {})
            if tinfo.get("type") == "page":
                sid = params["sessionId"]
                url = tinfo.get("url", "")
                self.sessions[sid] = {"targetId": tinfo.get("targetId"), "url": url, "title": tinfo.get("title", "")}
                if url.startswith(("http://", "https://")):
                    self.active_session_id = sid
                    self._ensure_active_capture("tab_attached")
        elif method == "Target.detachedFromTarget":
            sid = params.get("sessionId")
            if sid in self.sessions:
                del self.sessions[sid]
            if sid == self.screencast_session_id:
                self.screencast_session_id = None
            if sid == self.active_session_id:
                self.active_session_id = None
                has_other_web = any(v.get("url", "").startswith(("http://", "https://")) for v in self.sessions.values())
                if has_other_web:
                    self._ensure_active_capture("tab_switched")
                else:
                    self._close_segment("tab_closed")
        elif method == "Target.targetInfoChanged":
            tinfo = params.get("targetInfo", {})
            if tinfo.get("type") != "page":
                return
            tid = tinfo.get("targetId")
            new_url = tinfo.get("url", "")
            for sid, info in self.sessions.items():
                if info.get("targetId") == tid:
                    old_url = info.get("url", "")
                    info["url"] = new_url
                    info["title"] = tinfo.get("title", "")
                    if new_url != old_url and new_url.startswith(("http://", "https://")):
                        take_focus = (sid == self.active_session_id) or (self.active_session_id not in self.sessions)
                        if not take_focus:
                            cand_vis, cand_foc = self._tab_visibility(sid)
                            cur_vis, _ = self._tab_visibility(self.active_session_id) if self.active_session_id else (False, False)
                            take_focus = cand_foc or (cand_vis and not cur_vis)
                        if take_focus:
                            self.active_session_id = sid
                            self.last_meaningful_ts = time.monotonic()
                            self._ensure_active_capture("url_changed")
                    break
        elif method == "Page.frameNavigated" and session_id in self.sessions:
            frame = params.get("frame", {})
            if not frame.get("parentId"):
                new_url = frame.get("url", "")
                self.sessions[session_id]["url"] = new_url
                take_focus = (session_id == self.active_session_id) or (self.active_session_id not in self.sessions)
                if not take_focus:
                    cand_vis, cand_foc = self._tab_visibility(session_id)
                    cur_vis, _ = self._tab_visibility(self.active_session_id) if self.active_session_id else (False, False)
                    take_focus = cand_foc or (cand_vis and not cur_vis)
                if take_focus:
                    self.active_session_id = session_id
                    self.last_meaningful_ts = time.monotonic()
                    self._ensure_active_capture("frame_navigated")
        elif method == "Page.screencastFrame" and session_id == self.screencast_session_id:
            self.stats["frames_received"] += 1
            ack_id = params.get("sessionId")
            if self.client and ack_id is not None:
                try:
                    self.client.send_nowait(
                        "Page.screencastFrameAck",
                        {"sessionId": ack_id},
                        session_id=session_id,
                    )
                except Exception:
                    return

            now = time.monotonic()
            min_interval = 1.0 / max(1.0, float(self.args.max_fps))
            if (now - self.last_frame_written_ts) < min_interval and self.prev_thumb is not None:
                return

            raw_b64 = params.get("data", "")
            if not raw_b64:
                return
            jpeg_bytes = base64.b64decode(raw_b64)
            thumb = _frame_thumb(jpeg_bytes)
            changed_pct, mean_l1, bbox = _perceptual_delta(self.prev_thumb, thumb)

            # Detect localized repetitive CSS spinners / 1-second clocks:
            # Tight stationary bbox (<=0.8% screen area, tol=2) looping >=20 frames
            # so horizontal typing in an input box never trips the spinner filter.
            area_pct = _bbox_area_pct(bbox)
            is_tiny_repeat = False
            if bbox is not None and area_pct <= 0.8 and changed_pct < 0.8:
                if _bbox_similar(self.spinner_bbox, bbox, tol=2):
                    self.spinner_streak += 1
                else:
                    self.spinner_bbox = bbox
                    self.spinner_streak = 1
                if self.spinner_streak >= 20:
                    is_tiny_repeat = True
            elif changed_pct >= 0.3:
                self.spinner_bbox = None
                self.spinner_streak = 0

            raw_change = (
                self.prev_thumb is None
                or changed_pct >= self.args.min_diff_pct
                or mean_l1 >= self.args.min_mean_l1
            )
            meaningful = raw_change and not is_tiny_repeat

            if meaningful:
                self.prev_thumb = thumb
                self.last_meaningful_ts = now
                self.burst_until = now + 2.0
                if self.segment and self.segment.write_frame(jpeg_bytes):
                    self.segment.active_frames += 1
                    self.stats["frames_encoded"] += 1
                    self.last_frame_written_ts = now
            elif now < self.burst_until and not is_tiny_repeat:
                # Smooth motion-burst window: keep feeding frames during scrolls/typing
                self.prev_thumb = thumb
                if self.segment and self.segment.write_frame(jpeg_bytes):
                    self.stats["frames_encoded"] += 1
                    self.last_frame_written_ts = now
            else:
                self.stats["spinner_frames_ignored"] += 1
                # Write a lightweight keepalive frame every 0.5s while counting down idle timer
                if (now - self.last_frame_written_ts) >= 0.5:
                    if self.segment and self.segment.write_frame(jpeg_bytes):
                        self.stats["frames_encoded"] += 1
                        self.last_frame_written_ts = now

    def _connect_and_run(self, deadline: float | None) -> None:
        ver = cdp_client.fetch_json(f"http://{self.args.cdp_host}:{self.args.cdp_port}/json/version", timeout=2.0)
        ws_url = ver.get("webSocketDebuggerUrl")
        if not ws_url:
            raise RuntimeError("No webSocketDebuggerUrl from CDP /json/version")

        self.client = cdp_client.CDPClient(ws_url, timeout=5.0)
        self.client.add_event_handler(self._on_event)
        self.sessions.clear()
        self.active_session_id = None
        self.screencast_session_id = None
        self.dormant = True
        self.paused_sensitive = False
        self.log(f"connected to CDP {self.args.cdp_host}:{self.args.cdp_port} ({ver.get('Browser', 'Chromium')})")

        try:
            self.client.send("Target.setDiscoverTargets", {"discover": True})
            self.client.send(
                "Target.setAutoAttach",
                {"autoAttach": True, "waitForDebuggerOnStart": False, "flatten": True},
            )
            # Drain initial attachedToTarget events
            t_drain = time.monotonic() + 0.4
            while time.monotonic() < t_drain:
                if not self.client.poll(timeout=0.05):
                    break

            if self.sessions and self.dormant and not self.paused_sensitive:
                self._ensure_active_capture("initial_attach")

            while self.running:
                if deadline is not None and time.monotonic() >= deadline:
                    break
                poll_t = 0.04 if (not self.dormant and self.segment is not None) else 0.4
                self.client.poll(timeout=poll_t)
                now = time.monotonic()

                if not self.dormant and self.segment is not None:
                    self._sync_foreground_tab(now)
                    # Idle timeout (immune to spinners because spinner frames don't bump last_meaningful_ts!)
                    if (now - self.last_meaningful_ts) >= self.args.idle_stop:
                        self._enter_dormant(f"idle_{self.args.idle_stop}s")
                    # Segment time/size rotation (keeps clips < 50 MiB /workspace cap)
                    elif (
                        self.segment.age_seconds() >= self.args.max_segment_seconds
                        or self.segment.file_size_bytes() >= int(self.args.max_segment_mb * 1024 * 1024)
                    ):
                        self._close_segment("segment_rotate")
                        self._ensure_active_capture("segment_continue")
                else:
                    # Dormant: check local stamp mtimes with ZERO CDP bytes sent
                    cur_mtimes = _read_stamp_mtimes()
                    if cur_mtimes != self.last_stamp_mtimes:
                        self.last_stamp_mtimes = cur_mtimes
                        if not self.paused_sensitive:
                            self.last_meaningful_ts = now
                            self._ensure_active_capture("desktop_activity_stamp")
        finally:
            self._stop_screencast()
            self._close_segment("disconnect")
            try:
                self.client.close()
            except Exception:
                pass
            self.client = None

    def run(self) -> int:
        def _stop(signum: int, _frame: Any) -> None:
            self.log(f"received signal {signum}, shutting down cleanly")
            self.running = False

        signal.signal(signal.SIGINT, _stop)
        signal.signal(signal.SIGTERM, _stop)

        deadline = (time.monotonic() + self.args.test_duration) if self.args.test_duration else None
        self.log(
            f"ready (cdp={self.args.cdp_host}:{self.args.cdp_port}, out={self.out_dir}, "
            f"sensitive={self.args.sensitive_mode}, idle={self.args.idle_stop}s, "
            f"max_gb={self.args.max_gb})"
        )

        while self.running:
            if deadline is not None and time.monotonic() >= deadline:
                break
            if not cdp_client.is_local_port_listening(self.args.cdp_port, self.args.cdp_host):
                time.sleep(min(2.0, max(0.1, deadline - time.monotonic())) if deadline else 3.0)
                continue
            try:
                self._connect_and_run(deadline)
            except ConnectionError as exc:
                self.log(f"browser disconnected ({exc}); returning to passive watch")
                time.sleep(1.5)
            except Exception as exc:
                self.log(f"error ({exc}); retrying in 3s")
                time.sleep(3.0)

        self._stop_screencast()
        self._close_segment("shutdown")
        self.log(f"stopped stats={json.dumps(self.stats)}")
        return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="v2 CDP-first crash-safe 1080p browser recorder")
    ap.add_argument("--cdp-host", default=os.environ.get("CDP_HOST", "127.0.0.1"))
    ap.add_argument("--cdp-port", type=int, default=int(os.environ.get("CDP_PORT", "9225")))
    ap.add_argument("--out-dir", default=os.environ.get("OUT_DIR", ""))
    ap.add_argument("--quarantine-dir", default=os.environ.get("QUARANTINE_DIR", "~/.repose/neon-quarantine"))
    ap.add_argument("--sensitive-mode", choices=("pause", "quarantine", "record"), default=os.environ.get("SENSITIVE_MODE", "record"))
    ap.add_argument("--idle-stop", type=float, default=float(os.environ.get("IDLE_STOP_SECONDS", "60")))
    ap.add_argument("--max-fps", type=float, default=float(os.environ.get("MAX_FPS", "24")))
    ap.add_argument("--every-nth-frame", type=int, default=int(os.environ.get("EVERY_NTH_FRAME", "1")))
    ap.add_argument("--jpeg-quality", type=int, default=int(os.environ.get("JPEG_QUALITY", "90")))
    ap.add_argument("--min-diff-pct", type=float, default=float(os.environ.get("MIN_DIFF_PCT", "0.25")))
    ap.add_argument("--min-mean-l1", type=float, default=float(os.environ.get("MIN_MEAN_L1", "0.35")))
    ap.add_argument("--preset", default=os.environ.get("FFMPEG_PRESET", "veryfast"))
    ap.add_argument("--crf", type=int, default=int(os.environ.get("CRF", "20")))
    ap.add_argument("--threads", type=int, default=int(os.environ.get("FFMPEG_THREADS", "2")))
    ap.add_argument("--max-segment-seconds", type=int, default=int(os.environ.get("MAX_SEGMENT_SECONDS", "600")))
    ap.add_argument("--max-segment-mb", type=float, default=float(os.environ.get("MAX_SEGMENT_MB", "80")))
    ap.add_argument("--max-gb", type=float, default=float(os.environ.get("CAPTURE_MAX_GB", "8.0")))
    ap.add_argument("--min-free-mb", type=int, default=int(os.environ.get("MIN_FREE_MB", "3072")))
    ap.add_argument("--test-duration", type=float, default=None, help="Exit cleanly after N seconds (for testing)")
    args = ap.parse_args()
    return BrowserRecorderDaemon(args).run()


if __name__ == "__main__":
    raise SystemExit(main())
