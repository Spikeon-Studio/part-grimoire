#!/usr/bin/env bash
# Run a command in the development container. The command gets this repository at /w and has no network.
# NET=1 gives it the network, for `blood pkg lock`. MOUNT=<folder> also gives it that folder, at the same path.
# BADBLOODCAD is the folder of the badbloodcad repository. Its library must have the native files: see setup.sh.
set -euo pipefail
cd "$(dirname "$0")/.."
lib="$(container/library.sh)/lib"
# A package must be a folder in the workspace, and it can not be a symbolic link. A mount point is correct.
mkdir -p out badbloodcad
net=(--network none)
if [ -n "${NET:-}" ]; then net=(); fi
mount=()
if [ -n "${MOUNT:-}" ]; then mount=(-v "$MOUNT:$MOUNT"); fi
cpus="$(nproc)"
if [ "$cpus" -gt 12 ]; then cpus=12; fi
exec docker run --rm "${net[@]}" --cpus "$cpus" --memory 12g --user "$(id -u):$(id -g)" \
    -e HOME=/cache -e GRIMOIRE_HOME=/w -e BLOOD_CC=/usr/bin/clang -v "${BADBLOODCAD_CACHE:-badbloodcad-cache}:/cache" \
    -v "$PWD:/w" -v "$lib:/w/badbloodcad:ro" "${mount[@]}" -w /w "$(container/image.sh)" bash -c "$*"
