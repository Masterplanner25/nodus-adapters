# nodus-adapters — Claude instructions

## What this is, and where it sits

A repository meant to hold channel-adapter packages, each in its own subdirectory. Today
it holds **one package**, in `base/`: **`nodus-adapter-base`**, published to **PyPI**
under that name (not `nodus-adapters`, which is not a distribution). It provides
`BaseChannelAdapter` (an ABC: subclasses implement `_do_connect`, `_do_send`,
`_do_subscribe`; it adds `connect()` with backoff and health recording) and
`ConnectionManager` (`start_all`, `stop_all`, `health_check_all` over a
`ChannelRegistry`).

- It depends on **`nodus-channels>=0.1.0`** (`C:\dev\nodus-channels`) and imports
  `Attachment`, `ChannelInfo`, `ChannelRegistry`, `Message` and
  `nodus_channels.health.HealthMonitor` from it. That is its only dependency.
- It does **not** depend on `nodus-lang` and is **not** a registered dependent (absent
  from `tools/nodus_lang_dependents.json` in `C:\dev\Coding Language`).
- **Who uses it:** `claw` (`C:\dev\claw`) declares it; its six adapters
  (`claw_discord`, `claw_slack`, ...) subclass `BaseChannelAdapter`, and
  `claw/channels/registry.py` and `claw/gateway/server.py` import it. The concrete
  adapters live there, not here.

Layout: the root has `README.md`, `CONTRIBUTING.md`, `LICENSE`, `SECURITY.md`,
`llms.txt`; `base/` has the package's own `pyproject.toml`, `CHANGELOG.md` and
`README.md`. There is no `pyproject.toml` at the root.

## Running and testing

```powershell
cd C:\dev\nodus-adapters\base
& "C:/dev/Coding Language/.venv/Scripts/python.exe" -m pytest -q
```

Run it from `base/`. From the repo root pytest collects the same tests but does not read
`base/pyproject.toml`'s `asyncio_mode = "auto"`, so the 5 async tests in
`test_connect_contract.py` fail there. The language repo's `.venv` has
`nodus-adapter-base` installed editable from `base/`, with `nodus-channels` (editable,
`C:\dev\nodus-channels`) and `pytest-asyncio`. Ruff is not configured here and
`ruff check .` reports unused imports and one E701.

**CI** (`.github/workflows/ci.yml`, since 2026-12-06) runs one job, `test`, on every push
and PR, in `base/`. It runs pytest on Python 3.11, 3.12 and 3.13 (the versions the
classifiers list; a new classifier needs a matching version in the job). It builds the
wheel and sdist on 3.11 and runs `twine check`. Then it installs the wheel in a clean
venv and, from `/tmp`, checks three things: the wheel brings `nodus-channels` from
PyPI, it ships `py.typed` and `LICENSE`, and a minimal adapter connects. `test` is the
required status check on `main`, with branches up to date, and the protection applies
to admins. If the job is renamed, the protection rule has to change with it.

`base/LICENSE` is a copy of the root `LICENSE`: license files must sit inside the
project directory, and 0.1.0 and 0.2.0 shipped without one. Keep the two identical.

## `connect()` and `ConnectionManager` (#2, fixed 2026-12-05)

- **`connect()` connects or raises.** It makes exactly `max_reconnect_attempts`
  attempts, waiting `_RECONNECT_BACKOFF[min(attempt, 4)]` between them, and re-raises the
  last error. `max_reconnect_attempts < 1` is a `ValueError` at construction. Until #2 it
  iterated over the sliced backoff table, so 0 attempts or more than 5 returned normally
  without connecting, and `start_all()` reported the channel `True`.
- **`start_all()` and `health_check_all()` are concurrent** (`asyncio.gather`); they used
  to await each adapter in turn despite saying otherwise.
- A failing `connect()` at the default 5 attempts sleeps 1 + 5 + 30 + 60 s before
  raising. A test that drives it must patch `asyncio.sleep`; the `slept` fixture in
  `base/tests/test_connect_contract.py` does, and records the delays.

## Install names

The distribution is `nodus-adapter-base`; `nodus-adapters` is not on PyPI. The root has
no `pyproject.toml`, so a dev install is `pip install -e base`. A new package goes in its
own root-level directory beside `base/` (until 2026-12-05 the README and CONTRIBUTING
said `adapters/<name>/`, which never existed).

## Version: one place

`base/pyproject.toml` (`version =`). There is no `__version__` in the package. The
README's **Status** line (`base/README.md`) and `llms.txt` repeat it in prose.

## Release

Published on PyPI (`nodus-adapter-base` 0.1.0, 0.2.0, 0.2.1). Tags `v0.1.0`, `v0.2.0` and `v0.2.1`
exist, each with a GitHub release. With one package in the repo, a plain `vX.Y.Z` tag is
unambiguous; a second package would need prefixed tags.

1. `base/CHANGELOG.md` `[Unreleased]` → `[X.Y.Z] — date`; bump `base/pyproject.toml`,
   the Status line in `base/README.md` and `llms.txt`.
2. Run the suite. PR to `main` and merge it (`main` requires a PR).
3. In `base/`: clear `dist/` (it holds the 0.1.0 build), then `python -m build` from a
   clean tree and `python -m twine check dist/*`.
4. `python -m twine upload dist/*` from `base/` (account-scoped token in `~/.pypirc`).
   **Never write a token into any file in any repo.**
5. Tag and create the GitHub release **only after** the upload succeeds.
6. `pip install nodus-adapter-base==X.Y.Z` in a fresh venv to confirm. PyPI's JSON API
   and simple index lag for minutes after an upload; that is not a failed upload.

## Repo mechanics

- **Default branch is `main`.** Branch, PR, the user merges. Commit with the
  `Co-Authored-By: Claude <model you are running> <noreply@anthropic.com>` trailer.
- A commit or PR body with `fix`/`close`/`resolve` before `#N` closes issue N on merge,
  even after "not". Only use them for issues the change resolves.
- The CHANGELOG is `base/CHANGELOG.md`; entries go in its `[Unreleased]` in the same PR
  as the change.
- `Session Handoff Summary.md` at the root is gitignored: local notes on where work
  stopped, replaced each session, never committed.
- Write files containing backslashes with the editor tools, not shell heredocs.
