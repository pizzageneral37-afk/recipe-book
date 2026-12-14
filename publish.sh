#!/usr/bin/env bash
# Rebuild per-user data/<hash>.json files + covers from /workspace/recipes and publish to GitHub Pages.
# Idempotent: commits and pushes only when something changed; exits 0 when done.
set -euo pipefail
cd "$(dirname "$0")"
export RECIPES_DIR="${RECIPES_DIR:-/workspace/recipes}"
python3 build.py
rm -f recipes.json
git rm -q --cached --ignore-unmatch recipes.json allowed_users.txt users.json allowed_chats.txt >/dev/null 2>&1 || true
git add -A index.html styles.css app.js data covers build.py publish.sh README-ops.md .nojekyll .gitignore tools 2>/dev/null || true
git add -u
# safety: never commit the user lists
for f in allowed_users.txt users.json allowed_chats.txt recipes.json; do
  if git ls-files --cached --error-unmatch "$f" >/dev/null 2>&1; then echo "publish: $f would be committed, aborting" >&2; exit 1; fi
done
if git diff --cached --quiet; then
  echo "publish: no changes"
  exit 0
fi
n=$(python3 - <<'PY'
import json,glob
slugs=set()
for f in glob.glob("data/*.json"):
    slugs.update(r["slug"] for r in json.load(open(f))["recipes"])
print(len(slugs))
PY
)
git -c user.name="${GIT_AUTHOR_NAME:-Food Bot}" -c user.email="${GIT_AUTHOR_EMAIL:-foodbot@users.noreply.github.com}" \
  commit -q -m "Update recipes ($n) $(date '+%Y-%m-%d %H:%M')"
for i in 1 2 3; do
  if git push -q origin HEAD:main; then echo "publish: pushed ($n recipes)"; exit 0; fi
  sleep 3; git pull -q --rebase origin main || true
done
echo "publish: push failed" >&2
exit 1
