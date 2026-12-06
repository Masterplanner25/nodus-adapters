# Contributing to nodus-adapters

## Setup (base package)

The package and its pytest configuration live in `base/`. Run the tests from
there: from the repository root, the async tests fail, because
`asyncio_mode = "auto"` is not picked up.

```bash
cd base
pip install -e ".[dev]"
pytest tests/ -q
```

## Adding a new adapter package

1. Create `<name>/` at the repository root, beside `base/`, with `pyproject.toml`,
   `nodus_adapter_<name>/`, and `tests/`
2. Extend `BaseChannelAdapter` from `nodus-adapter-base`
3. Add the new package to the table in the root `README.md`
4. Add it to CI (`.github/workflows/ci.yml` runs in `base/` only), and give it
   its own `LICENSE` copy and CHANGELOG
5. Ensure `pytest tests/ -q` passes before opening a PR

## Code style

- Python 3.11+
- Type hints on all public methods
- `asyncio_mode = "auto"` in `pyproject.toml` for async tests

## Changing `BaseChannelAdapter`

Concrete adapters elsewhere subclass it; claw has six. A new abstract member, a
changed `_do_*` signature, or a change to what `connect()`, `send()` or
`health_check()` promise breaks them. Read "Compatibility for adapter authors"
in [`base/README.md`](base/README.md) first. In the PR, say what an existing
subclass has to change.

## Submitting changes

`main` is protected. Every change goes through a pull request, including the
maintainer's.

1. Fork the repo, or create a branch from `main`.
2. Add tests for any new behaviour.
3. Add an entry under `## [Unreleased]` in `base/CHANGELOG.md`, in the same PR.
4. Open a pull request saying what changes and why.
5. CI (`.github/workflows/ci.yml`) runs the `test` job:
   - pytest on Python 3.11, 3.12 and 3.13;
   - builds the wheel and sdist and checks them with `twine check`;
   - installs the wheel in a clean venv and connects a minimal adapter.

   The PR can merge only when `test` passes and the branch is up to date with
   `main`. Use "Update branch" on the PR if it falls behind.
