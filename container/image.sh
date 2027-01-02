#!/usr/bin/env bash
# Print the name of the Docker image with the Blood compiler. IMAGE selects a different image.
set -euo pipefail
version="$(sed -n 's/.*toolchain: "\(.*\)".*/\1/p' "$(dirname "$0")/../workspace.blood")"
printf '%s\n' "${IMAGE:-badbloodcad:$version}"
