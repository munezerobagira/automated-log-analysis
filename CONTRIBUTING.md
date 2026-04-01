# Contributing

## Coding standards

- Python formatting: black
- Linting: ruff
- Typing: mypy (typed function signatures required)
- Security scanning: bandit
- Tests: pytest for service logic

## Development workflow

1. Create a feature branch.
2. Make focused changes with tests.
3. Run all quality gates locally.
4. Open PR with problem statement, change summary, and validation evidence.

## Commit quality

- Keep commits small and descriptive.
- Avoid mixing refactor and feature changes in a single commit.
- Include test updates for behavioral changes.

## Security requirements

- Do not hardcode secrets.
- Read credentials from environment variables.
- Do not expose internal stack traces to API users.
