# Git Workflow

## Branches
- `main`: always passing CI
- `develop`: integration branch (optional)
- Feature branches: `feature/<short-name>`, e.g. `feature/loans`, `feature/fine-strategy`
- Fixes: `fix/<short-name>`; docs: `docs/<short-name>`; tests: `test/<short-name>`

## Commit messages
`type: short imperative summary` with types feat, fix, test, docs, refactor, ci, chore.
TDD commits: `test: add failing test for late fine` then `feat: implement late fine`.

## Pull requests
- One feature per PR, using `.github/PULL_REQUEST_TEMPLATE.md`
- CI must pass; at least one review comment before merge
- Keep evidence of one accepted PR and one rejected/revised PR (screenshots for report)

## Merge conflict
Keep a note of the conflict you hit, the files involved, and how you resolved it
(report/git-notes.md).
