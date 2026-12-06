# Changelog — nodus-adapter-base

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning: [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

---

## [0.2.1] — 2026-12-06

### Added

- **The license file ships in the wheel and sdist.** `LICENSE` sat at the repository
  root, outside the package directory, so 0.1.0 and 0.2.0 were published without
  it. `base/LICENSE` is a copy, listed in `license-files`.
- **`py.typed`.** The package already had type hints, but without this marker mypy
  and other type checkers ignored them in an installed copy.
- **PyPI metadata.** Adds classifiers (Python 3.11–3.13, `Framework :: AsyncIO`,
  `Typing :: Typed`), keywords, and Changelog and Issues links. `license` is now the
  SPDX expression `"MIT"` rather than the deprecated `{ text = ... }` table.
- **README: "Compatibility for adapter authors".** Lists what a subclass provides
  and relies on, and which changes to `BaseChannelAdapter` break existing adapters.
- **`_do_disconnect()` hook (#6).** `disconnect()` now calls it to close the
  transport, then marks the adapter disconnected even if the close raised. A failing
  close is recorded on the health monitor and re-raised, as `send()` does. Through
  0.2.0 `disconnect()` only cleared the flag, so an adapter that implemented the
  documented hooks reported itself disconnected with its transport still open. The
  hook isn't abstract (the default closes nothing), and adapters that override
  `disconnect()` themselves, as claw's do, are unaffected.

---

## [0.2.0] — 2026-12-05

**A call that worked can now fail**: `max_reconnect_attempts=0` raises
`ValueError` at construction, and a `connect()` that ran out of attempts past
the fifth now raises instead of returning. That is why this is a minor.

### Fixed

- **#2: `connect()` could return without connecting or raising.** It iterated
  over the backoff table sliced to `max_reconnect_attempts`: with 0 it made no
  attempt, and with more than 5 it stopped after five failures without
  reaching the attempt that raises. Either way it returned normally, and
  `ConnectionManager.start_all()` reported the channel connected. It now makes
  exactly `max_reconnect_attempts` attempts (the delay stays at the table's
  last entry past its end) and raises the last error; fewer than 1 is refused
  when the adapter is constructed.
- **`start_all()` and `health_check_all()` ran one adapter at a time**, though
  both were documented as concurrent, so one adapter retrying through its
  backoff (up to 96 s at the default) delayed every adapter after it. Both now
  run the adapters concurrently.

---

## [0.1.0] — 2026-05-30

Initial release.

### Added

- **BaseChannelAdapter** — abstract base class for channel adapters.
  `connect()` with exponential backoff (`[1, 5, 30, 60, 300]` seconds,
  configurable `max_reconnect_attempts`). Health recording via `HealthMonitor`
  on every connect, send, and health-check call. Abstract interface:
  `channel_id`, `info`, `_do_connect`, `_do_send`, `_do_subscribe`;
  `_do_health_check` is an optional override (default: connected or not).
  *(Corrected 2026-12-05 against the v0.1.0 tag, where `_do_health_check` was
  never abstract.)*
  Concrete `send()`, `subscribe()`, `disconnect()`, `health_check()`.

- **ConnectionManager** — orchestrates a `ChannelRegistry` of adapters.
  `start_all()` connects all registered adapters concurrently; returns
  `{channel_id: bool}` success map. `stop_all()` disconnects all.
  `health_check_all()` runs health checks concurrently.

- **11 tests** covering connect, disconnect, send, health check, and
  `ConnectionManager` start/partial-failure/health scenarios.

- **Single dependency:** `nodus-channels>=0.1.0` (for `ChannelRegistry`,
  `ChannelInfo`, `Message`, `Attachment`, `HealthMonitor`).

[0.2.1]: https://github.com/Masterplanner25/nodus-adapters/releases/tag/v0.2.1
[0.2.0]: https://github.com/Masterplanner25/nodus-adapters/releases/tag/v0.2.0
[0.1.0]: https://github.com/Masterplanner25/nodus-adapters/releases/tag/v0.1.0
