# Releases

Each merge to `main` makes a new release, but a merge that changes only documentation, tests, or CI does not. You do not change the version by hand.

## The version

The version has three parts: `major.minor.revision`.

| Part | Increases for |
| --- | --- |
| major | A breaking change. A user must change a rubric, an incantation, or a command. |
| minor | A new feature. Old rubrics, incantations, and commands work as before. |
| revision | Bug fixes and internal changes to the code. |
| none | Only documentation, tests, CI, examples, or code comments. There is no release. |

## What the pipeline does

1. The Test workflow starts after the merge to `main`.
2. If all the tests are correct, the Release workflow starts.
3. `scripts/release.py` reads the commits since the last `v*` tag.
4. Jev reads the commits and selects the part of the version that increases.
5. If the level is none, the workflow stops. The next release includes these commits.
6. The workflow writes the version to `grimoire/version.blood` and `claude/.claude-plugin/plugin.json`. The Claude Code plugin always has the version of the command.
7. The workflow pushes a `Release X.Y.Z` commit to a temporary `release/vX.Y.Z` branch, and the Test workflow operates on it.
8. When the tests are correct, the workflow pushes the commit and a `vX.Y.Z` tag to `main` with a deploy key. It does not open a pull request.
9. The tag starts the Publish workflow. It builds the archive `part-grimoire-linux-x86_64.tar.gz`, installs it, and casts a part with it. Then it makes the GitHub release with the archive.

If `main` moved during the tests, the workflow stops. The tests of the newer commit start the release.

## Set the level

Add a trailer line to a commit message. Put the line alone, at the start of the line:

```text
Release-Level: minor
```

The values are `major`, `minor`, `revision`, and `none`. Use `none` to skip the release. The highest level in the commits wins. Then the workflow does not use Jev. The words in the body text do not set the level.

If you change the version in `grimoire/version.blood`, the workflow keeps your version. It only adds the tag.

## When Jev can not select a level

A change always gets a release if Jev can not select a level:

- If the `OPENROUTER_API_KEY` secret is missing, the level is revision.
- If the call to Jev gives an error, the level is revision.
- If Jev selects major with a confidence below 0.6, the level is minor.

The release commit records the source of the decision and the confidence.

## The native libraries

The workflows need the native libraries of badbloodcad. The release `native` of badbloodcad has them as one compiled file. The first run downloads this file, and GitHub keeps the result in its cache. If the pinned commit of badbloodcad changes how it compiles them, and nobody published the new file, the workflow compiles them. This can take 30 minutes.

To use a new version of badbloodcad, write its commit to `container/badbloodcad.commit`.

## PyPI

PyPI has version 1.3.0, the last version in Python. Version 2 is not a Python package, so the workflow sends nothing to PyPI.

## Setup

1. Add the `OPENROUTER_API_KEY` secret to the repository.
2. Add a deploy key with write access. Put its private key in the `RELEASE_DEPLOY_KEY` secret.
3. Protect `main` with a ruleset, not with a classic branch protection rule. The ruleset requires the test checks and lets deploy keys bypass it.
4. Keep the names of the required checks the same as the job names in `test.yml`.
