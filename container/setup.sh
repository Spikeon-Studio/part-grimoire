#!/usr/bin/env bash
# Get all that the compiler needs: badbloodcad, its native libraries, the Docker image, and the Blood packages.
# A step that is already complete does nothing. The first run compiles OpenCascade, which can take 30 minutes.
set -euo pipefail
cd "$(dirname "$0")/.."
say() { printf '==> %s\n' "$*"; }
library="$(container/library.sh --get)"
image="$(container/image.sh)"
if ! docker image inspect "$image" >/dev/null 2>&1; then
    say "Making the image $image"
    docker build -t "$image" "$library/container"
fi
if [ ! -f "$library/lib/vendor/lib/libbadbloodcad_shim.a" ]; then
    say "Making the native libraries. This can take 30 minutes"
    "$library/container/native.sh"
fi
say "Getting the Blood packages"
NET=1 container/run.sh 'blood pkg fetch'
