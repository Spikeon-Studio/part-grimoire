# Releases

Each merge to `main` makes a new release, but a merge that changes only documentation, tests, or CI does not. You do not change the version by hand.

## The version

The version has three parts: `major.minor.revision`.

| Part | Increases for |
| --- | --- |
| major | A breaking change. A user must change a config, a command, or an import. |
| minor | A new feature. Old configs, commands, and imports work as before. |
| revision | Bug fixes and internal changes to the package code. |
| none | Only documentation, tests, CI, examples, or code comments. There is no release. |

## What the pipeline does

1. The Test workflow starts after the merge to `main`.
2. If all the tests are correct, the Release workflow starts.
3. `scripts/release.py` reads the commits since the last `v*` tag.
4. Jev reads the commits and selects the part of the version that increases.
5. If the level is none, the workflow stops. The next release includes these commits.
6. The workflow writes the version to `pyproject.toml`, `src/partgrimoire/__init__.py`, and `claude/.claude-plugin/plugin.json`. The Claude Code plugin always has the version of the package.
7. The workflow pushes a `Release X.Y.Z` commit to a temporary `release/vX.Y.Z` branch, and the Test workflow operates on it.
8. When the tests are correct, the workflow pushes the commit and a `vX.Y.Z` tag to `main` with a deploy key. It does not open a pull request.
9. The tag starts the Publish workflow, which sends the package to PyPI. The workflow also makes a GitHub release.

If `main` moved during the tests, the workflow stops. The tests of the newer commit start the release.

## Set the level

Add a trailer line to a commit message. Put the line alone, at the start of the line:

```text
Release-Level: minor
```

The values are `major`, `minor`, `revision`, and `none`. Use `none` to skip the release. The highest level in the commits wins. Then the workflow does not use Jev. The words in the body text do not set the level.

If you change the version in `pyproject.toml`, the workflow keeps your version. It only adds the tag.

## When Jev can not select a level

A change always gets a release if Jev can not select a level:

- If the `OPENROUTER_API_KEY` secret is missing, the level is revision.
- If the call to Jev gives an error, the level is revision.
- If Jev selects major with a confidence below 0.6, the level is minor.

The release commit records the source of the decision and the confidence.

## Setup

1. Add the `OPENROUTER_API_KEY` secret to the repository.
2. Add a deploy key with write access. Put its private key in the `RELEASE_DEPLOY_KEY` secret.
3. Protect `main` with a ruleset, not with a classic branch protection rule. The ruleset requires the test checks and lets deploy keys bypass it.
4. Keep the names of the required checks the same as the job names in `test.yml`.
