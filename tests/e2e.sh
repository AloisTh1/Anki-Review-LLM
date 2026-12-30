#!/bin/sh
# Full review in a throwaway Anki profile, off screen. Your own collection isn't opened.
# Usage: sh tests/e2e.sh http://localhost:11434/v1 qwen3:8b
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd)
base=$(mktemp -d)
trap 'rm -rf "$base"' EXIT
export ARL_MODEL="$2" ARL_OUT="${ARL_OUT:-$base}"
addon="$base/addons21/anki_review_llm"
mkdir -p "$addon" "$base/addons21/arl_e2e"
export ARL_PACKAGE="$repo/$(sh "$repo/build.sh")"
python3 -m zipfile -e "$ARL_PACKAGE" "$addon"
printf '{"config": {"base_url": "%s"}}' "$1" > "$addon/meta.json"
cp "$repo/tests/e2e_driver.py" "$base/addons21/arl_e2e/__init__.py"
# A fresh profile would stop on the language dialog.
"$(head -1 "$(command -v anki)" | cut -c3-)" - "$base" <<'PY'
import sys
from pathlib import Path
from aqt.profiles import ProfileManager
pm = ProfileManager(Path(sys.argv[1]))
pm.setupMeta()
pm.setLang("en_US")
pm.create("Test")
PY
ANKI_SINGLE_INSTANCE_KEY="arl-e2e-$$" QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 \
  timeout 300 anki -b "$base" -p Test
