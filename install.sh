#!/usr/bin/env bash
# Install part-grimoire for this user.
#
#   ./install.sh               install the command, and link it as part-grimoire
#   ./install.sh --uninstall   remove the command and its link
#
# In the archive of a release, the script copies the command that is in the archive. In a checkout of the repository, it
# first builds the command, which can take 30 minutes. It also makes the Docker image with the Blood compiler, and gets
# the Blood packages. You need Docker and a Linux computer with an x86-64 processor.
#
# PART_GRIMOIRE_HOME   the folder for the copy, default ~/.local/share/part-grimoire. The copy is in its folder `blood`.
# PART_GRIMOIRE_BIN    the folder for the link, default ~/.local/bin
set -euo pipefail

here="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
prefix="${PART_GRIMOIRE_HOME:-$HOME/.local/share/part-grimoire}"
target="$prefix/blood"
link="${PART_GRIMOIRE_BIN:-$HOME/.local/bin}/part-grimoire"

say() { printf '==> %s\n' "$*"; }
stop() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

# Only scripts/stage.sh writes the file installed.txt. Do not remove a folder that does not have it.
is_ours() { [ -f "$target/installed.txt" ]; }

uninstall() {
    if [ "$(readlink "$link" || true)" = "$target/bin/part-grimoire" ]; then
        rm "$link"
        say "Removed the link $link"
    fi
    if [ ! -e "$target" ]; then say "There is no copy in $target"; return; fi
    is_ours || stop "$target is not a copy of part-grimoire"
    rm -r "$target"
    say "Removed $target"
}

case "${1:-}" in
    '') ;;
    --uninstall) uninstall; exit 0 ;;
    -h | --help) sed -n '2,13s/^# \{0,1\}//p' "${BASH_SOURCE[0]}"; exit 0 ;;
    *) stop "unknown option: $1" ;;
esac

[ "$(uname -sm)" = "Linux x86_64" ] || stop "part-grimoire operates only on Linux with an x86-64 processor"
docker info >/dev/null 2>&1 || stop "Docker does not answer. Install it from https://docs.docker.com/engine/install/, and make sure that \`docker info\` operates without sudo"
[ "$here" != "$target" ] || stop "this is the installed copy. Use the script of an archive or of a checkout"
if [ -e "$target" ] && ! is_ours; then stop "$target is not a copy of part-grimoire. Move it first"; fi
if [ -e "$link" ] && [ ! -L "$link" ]; then stop "$link is a file and not a link. Move it first"; fi

mkdir -p "$prefix" "$(dirname "$link")"
new="$(mktemp -d "$prefix/blood.XXXXXX")"
trap 'rm -rf "$new"' EXIT
chmod 755 "$new"

if [ -f "$here/installed.txt" ]; then
    say "Copying the files to $target"
    cp -r "$here/." "$new"
    image="$(sed -n 's/^image //p' "$new/installed.txt")"
    if ! docker image inspect "$image" >/dev/null 2>&1; then
        say "Making the Docker image $image"
        docker build -t "$image" "$new/container"
    fi
    say "Getting the Blood packages"
    docker run --rm --user "$(id -u):$(id -g)" -e HOME=/cache -v "${BADBLOODCAD_CACHE:-badbloodcad-cache}:/cache" \
        -v "$new/home:/w" -w /w "$image" blood pkg fetch
else
    "$here/container/setup.sh"
    say "Building the command"
    "$here/scripts/stage.sh" "$new"
fi
"$new/bin/part-grimoire" --version >/dev/null || stop "the new copy does not start"

old="$prefix/blood.old.$$"
if [ -e "$target" ]; then mv "$target" "$old"; fi
mv "$new" "$target"
if [ -e "$old" ]; then rm -r "$old"; fi

before="$(readlink "$link" || true)"
ln -sfn "$target/bin/part-grimoire" "$link"
say "$link starts part-grimoire $("$link" --version)"
if [ -n "$before" ] && [ "$before" != "$target/bin/part-grimoire" ]; then
    say "Before, it started $before. To use that version again: ln -sfn '$before' '$link'"
fi
case ":$PATH:" in
    *":$(dirname "$link"):"*) ;;
    *) say "Add $(dirname "$link") to your PATH" ;;
esac
say "Next: part-grimoire augur"
