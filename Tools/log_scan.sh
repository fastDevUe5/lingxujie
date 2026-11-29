#!/usr/bin/env bash
# Read the editor log: hard failures first, then new errors and warnings against the known-good list.
#
#   bash Tools/log_scan.sh              newest log, current editor session only
#   bash Tools/log_scan.sh --whole-log  the whole file, including earlier sessions
#   bash Tools/log_scan.sh --all --top 20
#
# Exit code = problems worth reading (hard failures + errors/warnings not on Assets/Map/log_allowlist.json).
#
# Use this after every rebuild and every long operation. In this project every real answer has come out of
# this file - the Nanite/additive rejection, the validator ensure, the corrupt third-party texture, and the
# KeyError that had silently disabled the loss gate (2026-11-29).
#
# Keep this file ASCII-only.

set -uo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

py "$(cygpath -w "$LXJ_ROOT/Tools/log_scan.py")" "$@"
STATUS=$?
log "log scan exit code: $STATUS (0 = nothing new worth reading)"
exit "$STATUS"
