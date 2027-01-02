#!/usr/bin/env bash
# Print a folder with the comparison scripts of badbloodcad. The first run takes them from the history of badbloodcad,
# because its later commits do not have them.
set -euo pipefail
cd "$(dirname "$0")/.."
commit=d727bf057ebd143abcc7f2923c5e553238607137
folder="$PWD/out/badbloodcad-parity"
if [ ! -d "$folder" ]; then
    rm -rf "$folder.git" "$folder.new"
    git init -q --bare "$folder.git"
    git -C "$folder.git" fetch -q --depth 1 https://github.com/Spikeon-Studio/badbloodcad "$commit"
    mkdir "$folder.new"
    git -C "$folder.git" archive FETCH_HEAD parity tools | tar -x -C "$folder.new"
    rm -rf "$folder.git"
    mv "$folder.new" "$folder"
fi
printf '%s\n' "$folder"
