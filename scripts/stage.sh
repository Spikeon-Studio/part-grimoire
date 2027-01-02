#!/usr/bin/env bash
# Build part-grimoire, and copy all that the installed command needs to a new folder.
# Use: scripts/stage.sh <folder>. First run container/setup.sh. `install.sh` and the Publish workflow use this script.
set -euo pipefail
cd "$(dirname "$0")/.."
new="${1:?give the new folder}"
library="$(container/library.sh)"
image="$(container/image.sh)"

container/run.sh 'blood build grimoire_cli.main -o out/grimoire --release'

mkdir -p "$new/bin" "$new/home" "$new/claude" "$new/.claude-plugin" "$new/container"
cp out/grimoire "$new/grimoire"
cp bin/blood "$new/bin/blood"
cp -r grimoire "$new/home/grimoire"
cp -r "$library/lib" "$new/home/badbloodcad"
cp package.lock cli/mcp/viewer.html "$new/home/"
# Only `blood pkg fetch` of the installer uses these two files. A cast writes its own workspace. The package file of the
# command is necessary, because package.lock also has the packages of the command.
mkdir "$new/home/cli"
cp cli/package.blood "$new/home/cli/"
printf 'Workspace {\n    members: ["badbloodcad", "grimoire", "cli"]\n    toolchain: "%s"\n}\n' "${image#*:}" > "$new/home/workspace.blood"
cp "$library/container/Dockerfile" "$new/container/"
cp .claude-plugin/marketplace.json "$new/.claude-plugin/"
cp -r claude/.claude-plugin claude/.mcp.json claude/commands claude/skills "$new/claude/"
cp install.sh LICENSE "$new/"

{
    printf '#!/usr/bin/env bash\n# Start part-grimoire. scripts/stage.sh of the repository made this file.\nset -euo pipefail\n'
    # shellcheck disable=SC2016
    printf 'export BADBLOODCAD_IMAGE="${BADBLOODCAD_IMAGE:-%s}"\n' "$image"
    cat <<'END'
here="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"
# a cast copies the library to its temporary folder, so that folder must be on the disk and not in the memory
temporary="${XDG_CACHE_HOME:-$HOME/.cache}/part-grimoire/tmp"
mkdir -p "$temporary"
export GRIMOIRE_HOME="${GRIMOIRE_HOME:-$here/home}" TMPDIR="${TMPDIR:-$temporary}" PATH="$here/bin:$PATH"
exec "$here/grimoire" "$@"
END
} > "$new/bin/part-grimoire"
chmod 755 "$new/bin/part-grimoire"

# the commit of a folder, and a note if it has changes that are not in the commit
commit() { printf '%s%s' "$(git -C "$1" rev-parse --short HEAD)" "$([ -z "$(git -C "$1" status --porcelain)" ] || echo ' with changes')"; }
printf 'part-grimoire %s\nbadbloodcad %s\nimage %s\n' "$(commit .)" "$(commit "$library")" "$image" > "$new/installed.txt"
