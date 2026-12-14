#!/usr/bin/env python3
"""Minimal zero-dependency RFC 6455 WebSocket + Chrome DevTools Protocol client.

Designed for localhost loopback CDP connections (ws://127.0.0.1:9225/...) on
stock Ubuntu 24.04 Python 3.12 without pip/npm dependencies.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import select
import socket
import struct
import time
import urllib.parse
import urllib.request
from typing import Any, Callable

WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


def is_local_port_listening(port: int, host: str = "127.0.0.1") -> bool:
    """Passively check /proc/net/tcp for a listening IPv4 socket with zero packets sent.

    Critical for Repose: avoids connecting to 9224 (which wakes Chromium) and
    avoids generating TCP traffic on 9225 while idle.
    """
    try:
        octets = [int(x) for x in host.split(".")]
        if len(octets) != 4:
            return False
        # /proc/net/tcp stores IPv4 in little-endian hex
        ip_hex = f"{octets[3]:02X}{octets[2]:02X}{octets[1]:02X}{octets[0]:02X}"
        port_hex = f"{port:04X}"
        target = f"{ip_hex}:{port_hex}"
        with open("/proc/net/tcp", "r", encoding="ascii") as fh:
            next(fh, None)
            for line in fh:
                parts = line.split()
                if len(parts) >= 4 and parts[1] == target and parts[3] == "0A":
                    return True
    except OSError:
        return False
    return False


def fetch_json(url: str, timeout: float = 2.0) -> Any:
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


class SimpleWS:
    """RFC 6455 client for ws://localhost endpoints (supports >64KB frames & fragmentation)."""

    def __init__(self, ws_url: str, timeout: float = 5.0):
        p = urllib.parse.urlsplit(ws_url)
        if p.scheme != "ws":
            raise ValueError(f"Only ws:// supported, got {ws_url}")
        host = p.hostname or "127.0.0.1"
        port = p.port or 80
        path = p.path or "/"
        if p.query:
            path += "?" + p.query

        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self._buf = bytearray()
        self.bytes_sent = 0
        self.bytes_recv = 0
        self.closed = False

        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        ).encode("ascii")
        self.sock.sendall(req)
        self.bytes_sent += len(req)

        # Read HTTP upgrade response headers
        while b"\r\n\r\n" not in self._buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("EOF during WebSocket handshake")
            self._buf.extend(chunk)
        header_end = self._buf.index(b"\r\n\r\n") + 4
        header_bytes = bytes(self._buf[:header_end])
        del self._buf[:header_end]

        header_text = header_bytes.decode("latin1")
        lines = header_text.split("\r\n")
        if "101" not in lines[0]:
            raise ConnectionError(f"WebSocket handshake failed: {lines[0]}")
        expected = base64.b64encode(hashlib.sha1((key + WS_GUID).encode("ascii")).digest()).decode("ascii")
        headers = {}
        for ln in lines[1:]:
            if ":" in ln:
                k, v = ln.split(":", 1)
                headers[k.strip().lower()] = v.strip()
        if headers.get("sec-websocket-accept") != expected:
            raise ConnectionError("WebSocket Sec-WebSocket-Accept mismatch")

    def fileno(self) -> int:
        return self.sock.fileno()

    def _send_frame(self, opcode: int, payload: bytes) -> None:
        if self.closed:
            raise ConnectionError("WebSocket closed")
        mask = os.urandom(4)
        length = len(payload)
        header = bytearray([0x80 | (opcode & 0x0F)])
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", length))
        header.extend(mask)
        # Fast XOR masking
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
        frame = bytes(header) + masked
        self.sock.sendall(frame)
        self.bytes_sent += len(frame)

    def send_text(self, text: str) -> None:
        self._send_frame(0x1, text.encode("utf-8"))

    def _read_exact(self, n: int) -> bytes:
        while len(self._buf) < n:
            chunk = self.sock.recv(max(65536, n - len(self._buf)))
            if not chunk:
                self.closed = True
                raise ConnectionError("WebSocket EOF")
            self.bytes_recv += len(chunk)
            self._buf.extend(chunk)
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def recv_message(self, timeout: float | None = None) -> str | None:
        """Wait up to timeout seconds for a complete text message.

        Returns None on timeout, raises ConnectionError on close/EOF.
        """
        if not self._buf and timeout is not None:
            r, _, _ = select.select([self.sock], [], [], timeout)
            if not r:
                return None

        self.sock.settimeout(max(5.0, (timeout or 5.0) + 2.0))
        fragments: list[bytes] = []
        while True:
            b0, b1 = self._read_exact(2)
            fin = bool(b0 & 0x80)
            opcode = b0 & 0x0F
            masked = bool(b1 & 0x80)
            length = b1 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._read_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._read_exact(8))[0]
            mask_key = self._read_exact(4) if masked else None
            payload = self._read_exact(length) if length else b""
            if mask_key:
                payload = bytes(b ^ mask_key[i & 3] for i, b in enumerate(payload))

            if opcode == 0x8:  # Close
                self.closed = True
                raise ConnectionError("WebSocket closed by peer")
            if opcode == 0x9:  # Ping
                self._send_frame(0xA, payload)
                continue
            if opcode == 0xA:  # Pong
                continue
            if opcode in (0x1, 0x2, 0x0):
                fragments.append(payload)
                if fin:
                    return b"".join(fragments).decode("utf-8", errors="replace")

    def close(self) -> None:
        if not self.closed:
            self.closed = True
            try:
                self._send_frame(0x8, b"")
            except OSError:
                pass
        try:
            self.sock.close()
        except OSError:
            pass


class CDPClient:
    """Synchronous/event-loop CDP client supporting browser-level flattened sessions."""

    def __init__(self, ws_url: str, timeout: float = 5.0):
        self.ws = SimpleWS(ws_url, timeout=timeout)
        self._next_id = 1
        self._event_handlers: list[Callable[[str, dict[str, Any], str | None], None]] = []
        self._queued_events: list[tuple[str, dict[str, Any], str | None]] = []

    @property
    def bytes_sent(self) -> int:
        return self.ws.bytes_sent

    def add_event_handler(self, fn: Callable[[str, dict[str, Any], str | None], None]) -> None:
        self._event_handlers.append(fn)

    def _dispatch_event(self, method: str, params: dict[str, Any], session_id: str | None) -> None:
        for fn in self._event_handlers:
            fn(method, params, session_id)

    def send(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        session_id: str | None = None,
        timeout: float = 10.0,
    ) -> dict[str, Any]:
        msg_id = self._next_id
        self._next_id += 1
        payload: dict[str, Any] = {"id": msg_id, "method": method}
        if params:
            payload["params"] = params
        if session_id:
            payload["sessionId"] = session_id
        self.ws.send_text(json.dumps(payload, separators=(",", ":")))

        deadline = time.monotonic() + timeout
        while True:
            rem = deadline - time.monotonic()
            if rem <= 0:
                raise TimeoutError(f"CDP timeout waiting for {method}")
            raw = self.ws.recv_message(timeout=rem)
            if raw is None:
                continue
            msg = json.loads(raw)
            if msg.get("id") == msg_id:
                # Flush any events queued while awaiting reply
                while self._queued_events:
                    em, ep, es = self._queued_events.pop(0)
                    self._dispatch_event(em, ep, es)
                if "error" in msg:
                    raise RuntimeError(f"CDP error on {method}: {msg['error']}")
                return msg.get("result", {})
            elif "method" in msg:
                self._queued_events.append((msg["method"], msg.get("params", {}), msg.get("sessionId")))

    def send_nowait(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        session_id: str | None = None,
    ) -> int:
        msg_id = self._next_id
        self._next_id += 1
        payload: dict[str, Any] = {"id": msg_id, "method": method}
        if params:
            payload["params"] = params
        if session_id:
            payload["sessionId"] = session_id
        self.ws.send_text(json.dumps(payload, separators=(",", ":")))
        return msg_id

    def poll(self, timeout: float = 0.25) -> bool:
        """Process one incoming CDP message if available. Returns True if a message arrived."""
        while self._queued_events:
            em, ep, es = self._queued_events.pop(0)
            self._dispatch_event(em, ep, es)
        raw = self.ws.recv_message(timeout=timeout)
        if raw is None:
            return False
        msg = json.loads(raw)
        if "method" in msg:
            self._dispatch_event(msg["method"], msg.get("params", {}), msg.get("sessionId"))
        return True

    def close(self) -> None:
        self.ws.close()
