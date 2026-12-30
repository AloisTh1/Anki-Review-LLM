#!/bin/sh
# Writes dist/Anki-Review-LLM_<version>.ankiaddon
set -eu
cd "$(dirname "$0")"
v=$(sed -n 's/.*"human_version": "\(.*\)".*/\1/p' manifest.json)
mkdir -p dist
rm -f "dist/Anki-Review-LLM_$v.ankiaddon"
python3 -m zipfile -c "dist/Anki-Review-LLM_$v.ankiaddon" __init__.py rephrase.py setup.py advanced.py config.json config.md manifest.json LICENSE.txt
echo "dist/Anki-Review-LLM_$v.ankiaddon"
