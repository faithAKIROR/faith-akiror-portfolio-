#!/usr/bin/env bash
# Builds netlify-publish/: the public static frontend only.
# No Django code, settings, .env, secrets or database files are copied.
# Run from the repository root:  bash scripts/build_netlify_publish.sh
set -euo pipefail
cd "$(dirname "$0")/.."

OUT=netlify-publish
rm -rf "$OUT"
mkdir -p "$OUT"

# Only the public frontend: homepage, project pages, static assets.
cp index.html "$OUT/"
cp -r projects "$OUT/"
cp -r static "$OUT/"

# Drop anything that is not a public asset.
find "$OUT" \( -name '__pycache__' -o -name '.DS_Store' -o -name '*.py' -o -name '*.pyc' \
  -o -name '.env*' -o -name '*.sqlite3' -o -name '*.map' -o -name '*.bak*' \) -prune -exec rm -rf {} +

# Fail if a backend or secret file slipped in.
if find "$OUT" -name '*.py' -o -name '.env*' -o -name 'manage.py' -o -name 'settings*' | grep -q .; then
  echo "ERROR: backend or secret files found in $OUT" >&2
  exit 1
fi

echo "netlify-publish built: $(find "$OUT" -type f | wc -l) files"
