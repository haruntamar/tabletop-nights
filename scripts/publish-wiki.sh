#!/usr/bin/env bash
# Publish docs/*.md to the GitHub wiki of this repository.
#
# The pages in docs/ are written so that they render in the repository (links end in .md,
# links to repository files are relative). The wiki needs page links without .md and
# absolute links to repository files, so this script rewrites them on the way.
#
# One-time setup: open the Wiki tab on GitHub and create the first page (any content).
# GitHub creates the wiki repository only then.
#
# Usage (Git Bash on Windows, or any bash), from the project root:
#   bash scripts/publish-wiki.sh            # build, commit and push the wiki
#   bash scripts/publish-wiki.sh --dry-run  # only build into ./.wiki-build and show the result

set -euo pipefail

REPO_URL="https://github.com/haruntamar/tabletop-nights"
BRANCH="main"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD="$ROOT/.wiki-build"
DRY_RUN=0
[ "${1:-}" = "--dry-run" ] && DRY_RUN=1

rm -rf "$BUILD"
if [ "$DRY_RUN" -eq 1 ]; then
    mkdir -p "$BUILD"
else
    git clone --quiet "$REPO_URL.wiki.git" "$BUILD"
    find "$BUILD" -maxdepth 1 -name '*.md' -delete
fi

for page in "$ROOT"/docs/*.md; do
    sed -E \
        -e "s#\]\(\.\./([^)]*)\)#](${REPO_URL}/blob/${BRANCH}/\1)#g" \
        -e "s#\]\(milestones/([^)]*)\)#](${REPO_URL}/blob/${BRANCH}/docs/milestones/\1)#g" \
        -e "s#\]\(ai-usage(/[^)]*)?\)#](${REPO_URL}/tree/${BRANCH}/docs/ai-usage\1)#g" \
        -e "s#(src|srcset)=\"assets/#\1=\"${REPO_URL}/raw/${BRANCH}/docs/assets/#g" \
        -e 's#\]\(([A-Za-z0-9_-]+)\.md(\#[^)]*)?\)#](\1\2)#g' \
        "$page" > "$BUILD/$(basename "$page")"
done

echo "Built $(find "$BUILD" -maxdepth 1 -name '*.md' | wc -l) wiki pages in $BUILD"

if [ "$DRY_RUN" -eq 1 ]; then
    echo "Dry run: nothing was pushed."
    exit 0
fi

cd "$BUILD"
git add -A
if git diff --cached --quiet; then
    echo "The wiki is already up to date."
else
    git commit --quiet -m "Update wiki from docs/ ($(git -C "$ROOT" rev-parse --short HEAD))"
    git push --quiet
    echo "Published: $REPO_URL/wiki"
fi
cd "$ROOT"
rm -rf "$BUILD"
