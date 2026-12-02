#!/usr/bin/env bash
# package_submission.sh -- builds the submission ZIP. Usage: ./package_submission.sh https://github.com/<user>/<repo> [output.zip]
# Substitutes the SAME GitHub URL into README.md and the management recommendation (the brief requires them to match), then zips the project.
set -euo pipefail
URL="${1:?Usage: $0 <github_url> [output.zip]}"
OUT="${2:-Project_Milestone_4_28359.zip}"
case "$URL" in https://github.com/*/*) ;; *) echo "URL must look like https://github.com/<user>/<repo>"; exit 1;; esac
case "$OUT" in /*) ;; *) OUT="$(pwd)/$OUT";; esac
ROOT="$(cd "$(dirname "$0")" && pwd)"; STAGE="$(mktemp -d)"; NAME="Project_Milestone_4"
cp -r "$ROOT/." "$STAGE/$NAME/" && find "$STAGE/$NAME" \( -name __pycache__ -o -name "*.pyc" -o -name ".DS_Store" -o -name "*.zip" \) -prune -exec rm -rf {} +
sed -i "s#{{GITHUB_URL}}#$URL#g" "$STAGE/$NAME/README.md" "$STAGE/$NAME/04_Report/management_recommendation.md"
grep -q "{{GITHUB_URL}}" "$STAGE/$NAME/README.md" "$STAGE/$NAME/04_Report/management_recommendation.md" && { echo "placeholder left"; exit 1; } || true
[ "$(grep -o "$URL" "$STAGE/$NAME/README.md" | head -1)" = "$URL" ] && [ "$(grep -o "$URL" "$STAGE/$NAME/04_Report/management_recommendation.md" | head -1)" = "$URL" ] || { echo "URL mismatch"; exit 1; }
(cd "$STAGE" && rm -f "$OUT" && zip -qr "$OUT" "$NAME")
echo "Created $OUT ($(du -h "$OUT" | cut -f1))"; rm -rf "$STAGE"
