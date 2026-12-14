#!/usr/bin/env bash
# Compatibility entrypoint for v2 CDP-first crash-safe browser recorder.
# Delegates to browser-recorder.py (uses stock Python 3.12 + PIL + numpy + ffmpeg).
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$SCRIPT_DIR/browser-recorder.py" "$@"
