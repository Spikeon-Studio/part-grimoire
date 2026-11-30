"""Tests for scripts/release.py. Jev is not called: the tests replace it."""

import importlib.util
import json
import pathlib
import subprocess

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "release.py"
spec = importlib.util.spec_from_file_location("release", SCRIPT)
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


@pytest.mark.parametrize("level, expected", [
    ("revision", "0.5.1"), ("minor", "0.6.0"), ("major", "1.0.0"),
])
def test_bump(level, expected):
    assert release.bump("0.5.0", level) == expected


def test_bump_refuses_a_bad_version():
    with pytest.raises(release.ReleaseError):
        release.bump("0.5", "minor")


def test_forced_level_takes_the_highest():
    log = ("Fix the cast\n\nRelease-Level: revision\n---\n"
           "Add glyphs\n\nrelease-level: Minor\n---")
    assert release.forced_level(log) == "minor"
    assert release.forced_level("Fix a typo\n---") is None


def test_forced_level_ignores_the_body_text():
    log = ("Add releases\n\nPut `[major]` or `Release-Level: major` in a "
           "commit message.\n- `Release-Level: major`\n---")
    assert release.forced_level(log) is None


def answer(p1, p2, p3, p0=0.0):
    """A Jev score answer. p0 is none, p1 revision, p2 minor, p3 major."""
    return {"type": "score", "score": p1 + 2 * p2 + 3 * p3,
            "confidence": max(p0, p1, p2, p3),
            "probabilities": {"0": p0, "1": p1, "2": p2, "3": p3}}


def test_level_from_answer():
    assert release.level_from_answer(answer(0.0, 0.1, 0.0, p0=0.9))[0] == "none"
    assert release.level_from_answer(answer(0.9, 0.1, 0.0))[0] == "revision"
    assert release.level_from_answer(answer(0.1, 0.8, 0.1))[0] == "minor"
    assert release.level_from_answer(answer(0.0, 0.1, 0.9))[0] == "major"


def test_an_unsure_major_becomes_minor():
    assert release.level_from_answer(answer(0.2, 0.3, 0.5))[0] == "minor"


def test_forced_level_none_is_the_lowest():
    log = "Fix the docs\n\nRelease-Level: none\n---\nFix a bug\n\nRelease-Level: revision\n---"
    assert release.forced_level(log) == "revision"
    assert release.forced_level("Fix the docs\n\nRelease-Level: none\n---") == "none"


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """A small git repository with the two version files and a v0.5.0 tag."""
    (tmp_path / "src" / "partgrimoire").mkdir(parents=True)
    pyproject = tmp_path / "pyproject.toml"
    init = tmp_path / "src" / "partgrimoire" / "__init__.py"
    pyproject.write_text('[project]\nname = "x"\nversion = "0.5.0"\n')
    init.write_text("__version__ = '0.5.0'\n")
    plugin = tmp_path / "claude" / ".claude-plugin" / "plugin.json"
    plugin.parent.mkdir(parents=True)
    plugin.write_text('{\n  "name": "x",\n  "version": "0.2.0",\n  "keywords": []\n}\n')
    monkeypatch.setattr(release, "ROOT", tmp_path)
    monkeypatch.setattr(release, "PYPROJECT", pyproject)
    monkeypatch.setattr(release, "INIT", init)
    monkeypatch.setattr(release, "PLUGIN", plugin)

    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True,
                       capture_output=True)

    git("init", "-q", "-b", "main")
    git("config", "user.email", "test@example.invalid")
    git("config", "user.name", "test")
    git("add", ".")
    git("commit", "-qm", "Release 0.5.0")
    git("tag", "v0.5.0")

    def commit(message):
        (tmp_path / "change.txt").write_text(message)
        git("add", ".")
        git("commit", "-qm", message)

    return commit


def test_no_commits_gives_no_version(repo):
    assert release.decide(key="")["version"] is None


def test_no_key_gives_a_revision(repo):
    repo("Add a feature")
    result = release.decide(key="")
    assert (result["version"], result["level"]) == ("0.5.1", "revision")


def test_commit_message_sets_the_level(repo, monkeypatch):
    monkeypatch.setattr(release, "ask_jev", lambda *a: pytest.fail("Jev called"))
    repo("Remove the old config keys\n\nRelease-Level: major")
    assert release.decide(key="k")["version"] == "1.0.0"


def test_jev_decides(repo, monkeypatch):
    sent = {}

    def fake(changes, key):
        sent["changes"] = changes
        return {"answers": {"level": answer(0.05, 0.9, 0.05)}}

    monkeypatch.setattr(release, "ask_jev", fake)
    repo("Add the scrying glass")
    result = release.decide(key="k")
    assert (result["version"], result["source"]) == ("0.6.0", "jev")
    assert "Add the scrying glass" in sent["changes"]


def test_only_documentation_gives_no_release(repo, monkeypatch):
    monkeypatch.setattr(release, "ask_jev",
                        lambda *a: {"answers": {"level": answer(0.1, 0.0, 0.0, p0=0.9)}})
    repo("Fix a typo in the docs")
    result = release.decide(key="k")
    assert (result["version"], result["level"]) == (None, "none")
    monkeypatch.setenv("OPENROUTER_API_KEY", "k")
    assert release.main(["--apply"]) == 0
    assert release.current_version() == "0.5.0"


def test_a_commit_message_can_skip_the_release(repo, monkeypatch):
    monkeypatch.setattr(release, "ask_jev", lambda *a: pytest.fail("Jev called"))
    repo("Fix the docs\n\nRelease-Level: none")
    assert release.decide(key="k")["version"] is None


def test_a_jev_error_gives_a_revision(repo, monkeypatch):
    def fail(changes, key):
        raise release.ReleaseError("HTTP 529")

    monkeypatch.setattr(release, "ask_jev", fail)
    repo("Add a feature")
    assert release.decide(key="k")["level"] == "revision"


def test_a_manual_release_keeps_its_version(repo):
    release.write_version("0.7.0")
    repo("Release 0.7.0")
    result = release.decide(key="")
    assert (result["version"], result["level"]) == ("0.7.0", "manual")


def test_write_version(repo):
    release.write_version("1.2.3")
    assert release.current_version() == "1.2.3"
    assert "__version__ = '1.2.3'" in release.INIT.read_text()
    assert '"version": "1.2.3"' in release.PLUGIN.read_text()
    assert '"keywords": []' in release.PLUGIN.read_text()


def test_the_plugin_has_the_version_of_the_package():
    plugin = json.loads(release.PLUGIN.read_text())
    assert plugin["version"] == release.current_version()
