#!/usr/bin/env bash
# Print the folder of the badbloodcad repository. It is $BADBLOODCAD, or the folder `badbloodcad` adjacent to this
# repository, or `out/badbloodcad`. With --get, the script downloads the commit in `badbloodcad.commit` if there is no folder.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
# in a git worktree, the adjacent folder is the one of the main checkout
main="$(git -C "$here" rev-parse --path-format=absolute --git-common-dir 2>/dev/null || true)"
folder="${BADBLOODCAD:-}"
for near in "$(dirname "${main%/.git}")/badbloodcad" "$(dirname "$here")/badbloodcad"; do
    if [ -z "$folder" ] && [ -f "$near/lib/package.blood" ]; then folder="$near"; fi
done
folder="${folder:-$here/out/badbloodcad}"
if [ "${1:-}" = --get ] && [ ! -f "$folder/lib/package.blood" ]; then
    git init -q "$folder"
    git -C "$folder" fetch -q --depth 1 https://github.com/Spikeon-Studio/badbloodcad "$(cat "$here/container/badbloodcad.commit")"
    git -C "$folder" checkout -q FETCH_HEAD
fi
printf '%s\n' "$folder"
