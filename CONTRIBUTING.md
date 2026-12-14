# Contributing

Cloud agents: follow `.cursor/skills/conventional-pr-titles/SKILL.md` for release-please PR titles.

## Conventional commits

Use [Conventional Commits](https://www.conventionalcommits.org/) on `main` (usually via the PR title / squash message):

| Prefix | Semver |
|--------|--------|
| `fix:` / `perf:` / `deps:` / `refactor:` | patch |
| `feat:` | minor |
| `feat!:` / `fix!:` / `BREAKING CHANGE:` footer | major |
| `chore:` / `docs:` / `ci:` / `test:` / `build:` | none |

Do **not** bump `pyproject.toml` or `__version__` in feature PRs. Merges to `main` open or update a **release-please** PR that bumps versions and `CHANGELOG.md` together. Only commit types listed above as patch/minor/major open that release PR; `chore`/`docs`/`ci`/`test`/`build` do not.

## Releases

1. Merge feature/fix PRs to `main` with conventional commit messages.
2. Review and merge the `chore(main): release …` PR from release-please.
3. Merging that PR tags the release (`vX.Y.Z`) and publishes the GitHub Release.
