#!/usr/bin/env bash
# Accept the current character replica without rebuilding or modifying assets.
# Output: Saved/CharacterAcceptance/report.md and character.png; exit 0 only on PASS.
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"
py "$LXJ_ROOT/Tools/character_acceptance.py" "$@"
