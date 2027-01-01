#!/bin/sh
# Writes dist/AnkiReword_<version>.ankiaddon
set -eu
cd "$(dirname "$0")"
v=$(sed -n 's/.*"human_version": "\(.*\)".*/\1/p' manifest.json)
mkdir -p dist
rm -f "dist/AnkiReword_$v.ankiaddon"
python3 -m zipfile -c "dist/AnkiReword_$v.ankiaddon" __init__.py rephrase.py setup.py advanced.py news.py update.py style.py logo.png CHANGELOG.md config.json config.md manifest.json LICENSE.txt
echo "dist/AnkiReword_$v.ankiaddon"
