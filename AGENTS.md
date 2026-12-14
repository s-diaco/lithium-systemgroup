# Agents

## Conventional PR titles (release-please)

This repo uses release-please on `main`. Squash-merge uses the **PR title** as the commit subject, so the title must be a conventional commit:

```
<type>: <short description>
```

| Type | When | Version bump |
| --- | --- | --- |
| `fix:` | Bug fix, typo, wrong behavior | patch |
| `feat:` | User-visible feature | minor |
| `chore:` | Tooling, deps, scripts with no user-facing change | none |
| `docs:` | Docs only | none |
| `ci:` | CI/workflow only | none |
| `test:` | Tests only | none |
| `build:` | Build system only | none |

Breaking change: add `!` after the type (`feat!: …`) or a `BREAKING CHANGE:` footer.

Set the conventional title when creating the PR, not only in the branch commit. Scope is optional (`fix(materials): …`). Prefer `fix:` for bugfixes/UI polish; use `feat:` only for new capability.

Examples:

- `fix: format order quantity with thousands separators`
- `feat: two-line material list primary cell`
- `chore: add one-time set_px_products_to_powder command`
- `ci: wire release-please for semver on main`
