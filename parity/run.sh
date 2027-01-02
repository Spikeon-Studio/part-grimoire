#!/usr/bin/env bash
# Cast fourteen chapters with version 1.3.0 of part-grimoire, which is a Python program, and with this version, and
# compare the pages. The script takes version 1.3.0 from its tag in the history of this repository.
# With arguments it compares only the chapters that you give, for example chapters outside this repository. Each chapter has
# two arguments: run.sh <folder of the Python chapter> <folder of the Blood chapter> [<Python> <Blood> ...]
# The Python chapter gets the rubric of the Blood chapter, so that the two versions make the same outputs. The compiler
# runs in the container. The program and the slicer run on this computer.
# PYTHON is a Python with the packages of part-grimoire, BADCAD is the folder of the badcad repository, and BADBLOODCAD is
# the folder of the badbloodcad repository.
# The pages of Python stay in out/parity. The script makes them again only if a chapter or the Python code changes.
# The first run takes about 5 minutes, because the Python version is slow to make the pictures of mantis and grid.
set -euo pipefail
cd "$(dirname "$0")/.."
python=${PYTHON:-python3}
parity/python.sh >/dev/null
old=out/python-1.3.0
BADBLOODCAD=$(container/library.sh)
export BADBLOODCAD PYTHONPATH="$BADBLOODCAD/parity:${BADCAD:?set BADCAD to the badcad repository}:$PWD/$old/src"
export PYTHONDONTWRITEBYTECODE=1
"$python" parity/api.py
container/run.sh 'blood build grimoire_cli.main -o out/grimoire --release'
chapters=()
for name in mantis demo cable-clip sensor-box; do chapters+=("$old/examples/$name examples/$name"); done
# The roll holder uses the STEP files of Multiboard, which are not in the repository.
if bin/part-grimoire interfaces | grep -q 'ok  . multiboard.lite_rail'; then
    chapters+=("$old/examples/roll-holder examples/roll-holder")
else
    echo "no comparison of roll-holder: download the files of multiboard.lite_rail (see docs/interfaces.md)"
fi
for name in grid traps fit sizes ring curves bent sensor cables; do chapters+=("parity/chapters/$name parity/chapters/$name"); done
if [ $# != 0 ]; then chapters=(); fi
while [ $# -ge 2 ]; do chapters+=("$1 $2"); shift 2; done
mkdir -p out/parity
work=$(mktemp -d out/parity/work.XXXXXX)
trap 'rm -r "$work"' EXIT

# The pages of Python for the chapter in the folder $1. The result is their folder. The other parameters go to the cast.
python_pages() {
    local key pages
    key=$(cat "$1"/* parity/python_cast.py "$old"/src/partgrimoire/*.py "$BADCAD"/badcad/*.py | sha256sum | cut -c1-16)
    pages=out/parity/$key
    if [ ! -f "$pages/done" ]; then
        "$python" parity/python_cast.py cast "$1" --renderer soft --force --out "$pages" "${@:2}" >"$1.log" 2>&1 || { cat "$1.log" >&2; return 1; }
        touch "$pages/done"
    fi
    echo "$pages"
}

compare() { # <folder of the Python chapter> <folder of the Blood chapter> <folder for the results>
    local pages data name options=()
    mkdir -p "$3/chapter"
    for data in "$1"/*.py "$1"/*.dxf "$1"/*.svg "$1"/*.ttf "$1"/visions.toml; do if [ -f "$data" ]; then cp "$data" "$3/chapter/"; fi; done
    # Python makes the cone of the roll holder as a B-spline surface that is 0.01 % too small. Blood has only exact cones.
    if [ -f "$3/chapter/holder.py" ]; then
        sed -i -e 's/^from badcad import /&conic, /' -e 's/circle(d=wide).extrude(\(.*\), scale_top=.*/conic(h=\1, d1=wide, d2=HOLE_D)/' "$3/chapter/holder.py"
        grep -q 'return conic(h=CHAMFER + 0.5, d1=wide, d2=HOLE_D)$' "$3/chapter/holder.py" || return 1
    fi
    "$python" parity/rubric.py "$1/rubric.toml" "$2/rubric.toml" >"$3/chapter/rubric.toml" || return 1
    if [ "$(basename "$2")" = bent ]; then
        options=(--allow-mesh)
        refused "$2" "$3" || return 1
    fi
    python_pages "$3/chapter" "${options[@]}" >"$3/python" & local casting=$!
    bin/part-grimoire cast "$2" -o "$3/blood" "${options[@]}" || return 1
    wait $casting || return 1
    pages=$(cat "$3/python")
    for page in "$pages"/*/; do
        name=$(basename "$page")
        if [ "$name" = demo ]; then wrong_pictures "$2" "$3/wrong" || return 1; fi
        echo "== $name"
        "$python" parity/pages.py "$page" "$3/blood/$name" "$3/wrong" || return 1
    done
}

# The two versions must refuse a chapter with a solid that is only a mesh, and give the same reason.
refused() { # <folder of the Blood chapter> <folder with the Python chapter, and for the results>
    local word
    if "$python" -m partgrimoire cast "$2/chapter" --renderer soft --out "$2/no" >"$2/python.txt" 2>&1; then echo "Python makes a page of $1"; return 1; fi
    if bin/part-grimoire cast "$1" -o "$2/no" >"$2/blood.txt" 2>&1; then echo "Blood makes a page of $1"; return 1; fi
    for word in python blood; do
        grep -qF 'not exact solids (a mesh operation made them), so no STEP file: bar. ' "$2/$word.txt" || { cat "$2/$word.txt"; return 1; }
    done
}

# Cast the demo chapter with rubrics that make wrong pictures. The comparison must find them.
wrong_pictures() { # <folder of the demo chapter> <folder for the results>
    local change
    for change in views style lines colour; do
        mkdir -p "$2/$change/chapter"
        cp "$1"/*.blood "$2/$change/chapter/"
        "$python" parity/rubric.py --wrong $change "$1/rubric.toml" >"$2/$change/chapter/rubric.toml"
        bin/part-grimoire cast "$2/$change/chapter" -o "$2/$change" >/dev/null || return 1
    done
}

jobs=() rc=0
for i in "${!chapters[@]}"; do
    while [ "$(jobs -rp | wc -l)" -ge 4 ]; do sleep 0.2; done
    read -ra folders <<<"${chapters[$i]}"
    mkdir "$work/$i"; compare "${folders[@]}" "$work/$i" >"$work/$i.txt" 2>&1 & jobs+=($!)
done
for i in "${!chapters[@]}"; do wait "${jobs[$i]}" || rc=1; cat "$work/$i.txt"; done
exit $rc
