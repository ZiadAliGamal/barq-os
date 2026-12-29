#!/bin/bash
# Publishes what build.sh made as a release on GitHub: publish.sh DIST SOURCES COMMIT
# DIST is WORK/dist, which belongs to root and is only read; SOURCES the list of commits (sources.txt). Needs gh with GH_TOKEN, and
# GITHUB_REPOSITORY. tests/test_publish.py runs it with a gh that only looks.
set -euo pipefail
NOTES=$(cd "$(dirname "$0")/../.." && pwd)/docs/release-notes.md
SOURCES=$(realpath "$2") COMMIT=$3
cd "$1"
stop() { echo "::error::$*"; exit 1; }

iso=$(ls BarqOS-*.iso) || stop "no ISO in $1"
update=$(ls BarqOS-*-update.tar) || stop "no update in $1"
mapfile -t changes < <(ls BarqOS-*-update-from-*.tar 2>/dev/null)
files=("$iso" "$iso.sha256" "$update" "${changes[@]}" blocks.bin updates.json "$SOURCES" changelog.md changelog.ar.md)
for file in "${files[@]}" "$NOTES"; do
    [[ -s $file && -r $file ]] || stop "$file is missing"
    (($(stat -c %s "$file") < 2147483648)) || stop "$file is larger than a file of a release may be"
done
name=${iso#BarqOS-}
tag=v${name%-x86_64.iso}
# It becomes public when all files are there. Installed computers read updates.json of the latest one.
gh release create "$tag" "${files[@]}" --repo "$GITHUB_REPOSITORY" --target "$COMMIT" --latest --title "Barq OS ${tag#v}" --notes-file "$NOTES" ||
    stop "GitHub did not take the release"
echo "::notice::$tag is published"
