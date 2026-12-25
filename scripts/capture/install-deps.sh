#!/usr/bin/env bash
# Install real terminal recording & 1080p rendering deps on a Repose Ubuntu VM:
# - asciinema (via apt-get, persisted across Repose base updates)
# - agg v1.9.0 static binary into ~/.local/bin/agg (lives in /home/dev, survives base updates)
# Supports both x86_64 (cloud/Azure) and aarch64 (Mac mini Own Hardware VMs).
set -euo pipefail

AGG_VERSION="${AGG_VERSION:-v1.9.0}"
LOCAL_BIN="${HOME}/.local/bin"
FORCE=0
if [[ "${1:-}" == "--force" ]]; then
  FORCE=1
fi

mkdir -p "$LOCAL_BIN"

if [[ "$FORCE" -eq 1 ]] || ! command -v asciinema >/dev/null 2>&1 || [[ ! -f /usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf ]] || [[ ! -f /usr/share/fonts/opentype/inter/Inter-Medium.otf ]]; then
  echo "Installing asciinema, JetBrains Mono, and Inter fonts via apt-get..."
  sudo apt-get update -qq
  sudo apt-get install -y -qq asciinema fonts-jetbrains-mono fonts-inter
else
  echo "asciinema and studio fonts already installed: $(asciinema --version)"
fi

if [[ "$FORCE" -eq 1 ]] || [[ ! -x "$LOCAL_BIN/agg" ]]; then
  ARCH="$(uname -m)"
  case "$ARCH" in
    x86_64|amd64)
      AGG_TARGET="x86_64-unknown-linux-gnu"
      ;;
    aarch64|arm64)
      AGG_TARGET="aarch64-unknown-linux-gnu"
      ;;
    *)
      echo "ERROR: unsupported architecture for agg: $ARCH" >&2
      exit 1
      ;;
  esac
  URL="https://github.com/asciinema/agg/releases/download/${AGG_VERSION}/agg-${AGG_TARGET}"
  echo "Downloading agg ${AGG_VERSION} (${AGG_TARGET}) to ${LOCAL_BIN}/agg..."
  TMP_BIN="$(mktemp "${LOCAL_BIN}/.agg.XXXXXX")"
  trap 'rm -f "$TMP_BIN"' EXIT
  curl -fsSL "$URL" -o "$TMP_BIN"
  chmod +x "$TMP_BIN"
  mv -f "$TMP_BIN" "${LOCAL_BIN}/agg"
  trap - EXIT
fi

echo "Verified:"
echo "  asciinema: $(asciinema --version)"
echo "  agg:       $("${LOCAL_BIN}/agg" --version)"
if [[ ":$PATH:" != *":${LOCAL_BIN}:"* ]]; then
  echo "Note: add ${LOCAL_BIN} to PATH if you invoke agg directly (capture scripts find it automatically)."
fi
