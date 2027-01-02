#!/usr/bin/env bash
# Build the tools of this repository, and start one. `scripts/tools.sh --help` shows the commands.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
{
    "$here/container/setup.sh" tools
    "$here/container/run.sh" 'cd tools && blood build grimoire_tools.main -o ../out/tools --release'
} >&2
exec "$here/out/tools" "$@"
