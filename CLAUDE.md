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

Running `python -m pytest -q` from the repo root collects the same tests. The language
repo's `.venv` has `nodus-adapter-base` installed editable from `base/`, with
`nodus-channels` and `pytest-asyncio`. **There is no CI in this repo**: a local run is the
only check before merge. Ruff is not configured here and `ruff check .` reports unused
imports and one E701.

That editable install was made from an earlier `pyproject.toml` that also declared
`nodus-http` and `nodus-events`, so `pip show nodus-adapter-base` still lists them. The
metadata is stale; the code it loads is this checkout.

## Know this before relying on `connect()` (checked 2026-12-05)

- **`connect()` can return without connecting or raising.** It loops over
  `_RECONNECT_BACKOFF[:max_reconnect_attempts]` (five delays, `[1, 5, 30, 60, 300]`) and
  raises only on attempt `max_reconnect_attempts - 1`. With `max_reconnect_attempts=0`
  the loop never runs; with more than 5 it stops after five failures without reaching
  that attempt. Either way it returns normally with the adapter not connected, and
  `ConnectionManager.start_all()` then reports that channel `True`.
- **Nothing in `ConnectionManager` is concurrent.** `start_all()`'s docstring and the
  CHANGELOG say `start_all()` and `health_check_all()` run "concurrently"; both await
  each adapter in turn, so one slow `connect()` delays every adapter after it.
- A full failing `connect()` at the default 5 attempts sleeps 1 + 5 + 30 + 60 s before
  raising. A test that drives it must patch `asyncio.sleep`.

## Docs that are wrong today

- `llms.txt` says "v0.1.0 — prepared, not yet published" and `pip install nodus-adapters`;
  the distribution is `nodus-adapter-base`, on PyPI since 2026-06-09. Its
  `pip install -e . --no-deps` fails at the root, which has no `pyproject.toml`.
- `base/CHANGELOG.md` also says "prepared, not yet published", and links
  `releases/tag/base-v0.1.0`; the tag is `v0.1.0`.
- `README.md` and `CONTRIBUTING.md` say a new adapter goes in `adapters/<name>/`; no
  `adapters/` directory exists, and `base/` sits at the root.

## Version: one place

`base/pyproject.toml` (`version =`). There is no `__version__` in the package. The
README's **Status** line (`base/README.md`) and `llms.txt` repeat it in prose.

## Release

Published on PyPI (`nodus-adapter-base` 0.1.0). Tag `v0.1.0` exists with GitHub release
"nodus-adapter-base v0.1.0". With one package in the repo, a plain `vX.Y.Z` tag is
unambiguous; a second package would need prefixed tags, which the CHANGELOG already
assumes.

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
