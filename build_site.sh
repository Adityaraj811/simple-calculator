#!/usr/bin/env sh
# Assemble the static website into _site/: the web UI plus the Python engine.
# Preview locally with:  ./build_site.sh && python3 -m http.server -d _site 8000
set -eu
cd "$(dirname "$0")"
rm -rf _site
mkdir -p _site/calculator
cp web/index.html web/style.css web/main.js _site/
cp calculator/core.py _site/calculator/core.py
touch _site/.nojekyll
echo "Site built in _site/"
