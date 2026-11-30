#!/usr/bin/env python3
"""Find the next version of part-grimoire after a merge to main.

The version has three parts: major.minor.revision. The script reads the
commits since the last v* tag. Jev (the TypeSafe decision model, through
OpenRouter) reads them and decides which part to increase. If the commits
change only documentation, tests, or CI, Jev selects "none". Then there is
no release, and the commits go into the next release.

A commit message can set the level with a trailer line, alone on its
line: "Release-Level: major", "Release-Level: minor", or
"Release-Level: revision", or "Release-Level: none". The highest level in the commits wins, and the
script does not ask Jev. The words in the body text do not set the level.

If pyproject.toml already has a version with no tag, a person made the
release commit by hand. The script then keeps that version and does not
increase it.

Usage:
    python scripts/release.py            # print the decision as JSON
    python scripts/release.py --apply    # also write the new version

The script uses only the standard library, so CI can run it without an
install. It reads the key from the OPENROUTER_API_KEY environment variable.
If the key is missing or Jev fails, the level is "revision", so that a
change always gets a release.

The release writes the version to pyproject.toml, to the package, and to
the manifest of the Claude Code plugin.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
PYPROJECT = ROOT / "pyproject.toml"
INIT = ROOT / "src" / "partgrimoire" / "__init__.py"
PLUGIN = ROOT / "claude" / ".claude-plugin" / "plugin.json"

ENDPOINT = "https://openrouter.ai/api/alpha/decisions"
MODEL = "typesafe/jev-1.14"
# "none" means no release: the commits change only documentation, tests, or CI.
LEVELS = ("none", "revision", "minor", "major")
# Jev must be this sure before the script makes a major release.
MAJOR_CONFIDENCE = 0.6
# The commit text that the script sends to Jev, at most.
MAX_CHANGES = 24000

VERSION_RE = re.compile(r'^version = "(\d+)\.(\d+)\.(\d+)"$', re.M)
INIT_RE = re.compile(r"^__version__ = '(\d+\.\d+\.\d+)'$", re.M)
PLUGIN_RE = re.compile(r'^(  "version": )"\d+\.\d+\.\d+"', re.M)
FORCE_RE = re.compile(
    r"^Release-Level:[ \t]*(major|minor|revision|none)[ \t]*$", re.I | re.M
)

QUESTIONS = {
    "level": {
        "type": "score",
        "instructions": (
            "These are the commits merged into a Python CAD tool since its last "
            "release. Which part of the version must increase?"
        ),
        "criteria": [
            "none: only documentation, tests, CI, examples, or code comments. "
            "The installed package works the same as before.",
            "revision: a bug fix, or an internal change to the package code. "
            "A user sees no new feature.",
            "minor: a new feature, command, option, or part type. "
            "Old configs, commands, and imports work as before.",
            "major: a breaking change. A user must change a config, a command, "
            "or an import, or a feature is removed.",
        ],
    }
}


class ReleaseError(RuntimeError):
    pass


def git(*args: str) -> str:
    out = subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=False
    )
    if out.returncode != 0:
        raise ReleaseError(f"git {' '.join(args)}: {out.stderr.strip()}")
    return out.stdout.strip()


def parse(version: str) -> tuple[int, int, int]:
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", version.strip())
    if not m:
        raise ReleaseError(f"{version!r} is not major.minor.revision")
    return int(m[1]), int(m[2]), int(m[3])


def bump(version: str, level: str) -> str:
    major, minor, revision = parse(version)
    if level == "major":
        return f"{major + 1}.0.0"
    if level == "minor":
        return f"{major}.{minor + 1}.0"
    if level == "revision":
        return f"{major}.{minor}.{revision + 1}"
    raise ReleaseError(f"unknown level {level!r}")


def current_version(text: str | None = None) -> str:
    text = PYPROJECT.read_text(encoding="utf-8") if text is None else text
    m = VERSION_RE.search(text)
    if not m:
        raise ReleaseError("pyproject.toml has no version = \"X.Y.Z\" line")
    return ".".join(m.groups())


def last_tag() -> str | None:
    try:
        return git("describe", "--tags", "--abbrev=0", "--match", "v[0-9]*")
    except ReleaseError:
        return None


def commit_log(since: str | None) -> str:
    span = f"{since}..HEAD" if since else "HEAD"
    return git("log", "--no-merges", "--format=%s%n%n%b%n---", span)


def diff_stat(since: str | None) -> str:
    if not since:
        return ""
    return git("diff", "--stat", f"{since}..HEAD")


def forced_level(log: str) -> str | None:
    """The highest level that a commit message asks for, or None."""
    found = {m.lower() for m in FORCE_RE.findall(log)}
    for level in reversed(LEVELS):
        if level in found:
            return level
    return None


def ask_jev(changes: str, key: str, timeout: float = 30.0) -> dict:
    body = json.dumps(
        {"model": MODEL, "state": changes, "questions": QUESTIONS}
    ).encode("utf-8")
    req = urllib.request.Request(
        ENDPOINT,
        data=body,
        method="POST",
        headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
            "X-Title": "part-grimoire-release",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", "replace")[:400]
        raise ReleaseError(f"Jev returned HTTP {err.code}: {detail}") from None
    except urllib.error.URLError as err:
        raise ReleaseError(f"Jev network error: {err.reason}") from None


def level_from_answer(answer: dict) -> tuple[str, float]:
    """Turn a Jev score answer into a level and its confidence."""
    probs = {int(k): float(v) for k, v in answer.get("probabilities", {}).items()}
    if probs:
        index = max(probs, key=probs.get)
    else:
        index = int(round(float(answer["score"])))
    index = min(max(index, 0), len(LEVELS) - 1)
    confidence = float(answer.get("confidence", probs.get(index, 0.0)))
    level = LEVELS[index]
    # A wrong major release costs more than a wrong minor release.
    if level == "major" and confidence < MAJOR_CONFIDENCE:
        level = "minor"
    return level, confidence


def decide(key: str | None = None) -> dict:
    version = current_version()
    tag = last_tag()

    # A person made the release commit by hand: keep that version.
    if tag is None or parse(version) > parse(tag):
        return {"version": version, "previous": tag, "level": "manual",
                "source": "pyproject.toml", "confidence": 1.0}

    log = commit_log(tag)
    if not log.strip():
        return {"version": None, "previous": tag, "level": None,
                "source": "no commits since the last tag", "confidence": 1.0}

    level = forced_level(log)
    if level:
        return result(version, tag, level, "commit message", 1.0)

    key = key if key is not None else os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        return {"version": bump(version, "revision"), "previous": tag,
                "level": "revision", "source": "default (no OPENROUTER_API_KEY)",
                "confidence": 0.0}

    changes = f"Commits:\n{log}\n\nFiles changed:\n{diff_stat(tag)}"[:MAX_CHANGES]
    try:
        payload = ask_jev(changes, key)
        level, confidence = level_from_answer(payload["answers"]["level"])
    except (ReleaseError, KeyError, ValueError, TypeError) as err:
        return {"version": bump(version, "revision"), "previous": tag,
                "level": "revision", "source": f"default ({err})",
                "confidence": 0.0}
    return result(version, tag, level, "jev", round(confidence, 3))


def result(version: str, tag: str, level: str, source: str,
           confidence: float) -> dict:
    """The decision. The level "none" gives no version and no release."""
    new = None if level == "none" else bump(version, level)
    return {"version": new, "previous": tag, "level": level,
            "source": source, "confidence": confidence}


def write_version(version: str) -> None:
    parse(version)
    text = PYPROJECT.read_text(encoding="utf-8")
    new, n = VERSION_RE.subn(f'version = "{version}"', text, count=1)
    if n != 1:
        raise ReleaseError("could not write the version to pyproject.toml")
    PYPROJECT.write_text(new, encoding="utf-8")

    text = INIT.read_text(encoding="utf-8")
    new, n = INIT_RE.subn(f"__version__ = '{version}'", text, count=1)
    if n != 1:
        raise ReleaseError(f"could not write the version to {INIT}")
    INIT.write_text(new, encoding="utf-8")

    text = PLUGIN.read_text(encoding="utf-8")
    new, n = PLUGIN_RE.subn(rf'\g<1>"{version}"', text, count=1)
    if n != 1:
        raise ReleaseError(f"could not write the version to {PLUGIN}")
    PLUGIN.write_text(new, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--apply", action="store_true",
                        help="write the new version to the version files")
    args = parser.parse_args(argv)
    try:
        result = decide()
        if args.apply and result["version"] and result["level"] != "manual":
            write_version(result["version"])
    except ReleaseError as err:
        print(f"release: {err}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
