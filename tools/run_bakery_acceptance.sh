#!/usr/bin/env bash
set -euo pipefail
: "${PAL_ROM:?Set PAL_ROM to a locally supplied Europe PAL ROM (never commit it)}"
command -v nestopia >/dev/null || { echo 'Nestopia is required for real acceptance captures' >&2; exit 2; }
test -f "$PAL_ROM" || { echo "PAL_ROM not found: $PAL_ROM" >&2; exit 2; }
python tools/bakery_art_pack.py
echo "Launch configuration: art/bakery/test/launch-1-1.json"
echo "ROM checksum is intentionally not recorded here; capture manually in Nestopia."
exec nestopia "$PAL_ROM"
