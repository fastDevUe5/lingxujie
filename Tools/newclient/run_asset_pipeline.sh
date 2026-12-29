#!/usr/bin/env bash
# Rebuild and gate the LXJNewClient original-placeholder asset pipeline.
# Default = deterministic placeholder rebuild + source/manifest gate + self-test +
# headless full import + import/placeholder gate.
# To keep existing real replacements, run the gates individually and skip
# gen_placeholders.py (that script intentionally rewrites the placeholder set).
set -euo pipefail
source Tools/env.sh

log "NEWCLIENT PIPELINE: 1/5 regenerate original placeholders + manifest"
py Tools/newclient/gen_placeholders.py

log "NEWCLIENT PIPELINE: 2/5 source + manifest gate"
py Tools/newclient/validate_sources.py

log "NEWCLIENT PIPELINE: 3/5 validator self-test"
py Tools/newclient/validate_sources.py --self-test

log "NEWCLIENT PIPELINE: 4/5 headless full import + import gate"
bash Tools/newclient/import_assets.sh full

log "NEWCLIENT PIPELINE: 5/5 placeholder provenance gate"
py Tools/newclient/check_placeholders.py

log "NEWCLIENT PIPELINE: PASS"
