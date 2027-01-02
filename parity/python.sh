#!/usr/bin/env bash
# Print the folder of version 1.3.0, the last Python version. The first run takes it from the tag v1.3.0 of this repository.
set -euo pipefail
cd "$(dirname "$0")/.."
folder="$PWD/out/python-1.3.0"
if [ ! -d "$folder" ]; then
    mkdir -p "$folder.new"
    git archive v1.3.0 src examples claude | tar -x -C "$folder.new"
    mv "$folder.new" "$folder"
fi
printf '%s\n' "$folder"
