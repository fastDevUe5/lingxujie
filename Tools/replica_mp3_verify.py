"""LXJ-462 verification: export all 12 MP3 sound assets with the official WAV exporter and
compare their PCM with R(source 16-bit PCM).  Delegates to ``replica_mp3_import.mode_verify``
so the projection and ledger logic exist once.

    bash Tools/uepy.sh Tools/replica_mp3_verify.py

A complete pass prints ASSETS / PCM_MISMATCH / FRAMES_MISMATCH / RATE_CHANNELS_MISMATCH /
BLOCKED_RECORDS / EXPORT_MISSING / LEDGER_SHA256 / RERUN_CHANGED / MP3_IMPORT: PASS.
"""

import os
import sys

import unreal

_TOOLS = os.path.join(unreal.Paths.project_dir(), "Tools")
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)

# The editor keeps sys.modules across run_python calls; force a fresh helper import (gotcha #155).
sys.modules.pop("replica_mp3_import", None)
import replica_mp3_import as M  # noqa: E402


def main():
    return M.mode_verify(None)


if __name__ in ("__mcp__", "__main__"):
    _exit_code = main()
    if __name__ != "__mcp__":
        raise SystemExit(_exit_code)
