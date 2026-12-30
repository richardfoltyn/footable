# Agent Instructions

This repository uses `uv` for package management and environment isolation.

## Running Commands

Run tests, formatting, linting, and type checking through `uv` to ensure consistent environment resolution.

### Executing Tests

To run the test suite:

```bash
uv run pytest
```

### Linting, Formatting, and Type Checking

`ruff` and `ty` are pre-installed tools. Do not install them or alternative tools such as `pyright`. Only check Python files modified by the agent and do not change unrelated files unless explicitly asked. Since this project uses `uv`, run both tools through `uv run`.

After modifying Python files, apply lint fixes before formatting:

```bash
uv run ruff check --fix <changed paths>
uv run ruff format <changed paths>
```

`ruff check` does not format code, even when Ruff's `fix` option is enabled. Always run `ruff format` after lint fixes.

Verify the final changes without modifying them:

```bash
uv run ruff check --no-fix <changed paths>
uv run ruff format --check <changed paths>
uv run ty check <changed paths>
```
