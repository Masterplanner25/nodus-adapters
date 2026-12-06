# nodus-adapter-base

**Abstract base class for [nodus-channels](https://github.com/Masterplanner25/nodus-channels) adapters.**

Provides the reconnect loop, health recording, and connection management
so concrete adapters (Slack, Discord, webhook, etc.) only implement the
three transport-specific methods.

> **Status:** v0.2.1 — published on [PyPI](https://pypi.org/project/nodus-adapter-base/).

---

## Install

```bash
pip install nodus-adapter-base
```

Requires `nodus-channels>=0.1.0`.

---

## What it provides

| Class | Purpose |
|---|---|
| `BaseChannelAdapter` | Abstract base with `connect()` retry backoff, health recording, `send()`, `subscribe()` |
| `ConnectionManager` | `start_all()`, `stop_all()`, `health_check_all()` across a `ChannelRegistry` |

---

## Implementing an adapter

```python
from nodus_channels import ChannelInfo, Message
from nodus_adapter_base import BaseChannelAdapter

class SlackAdapter(BaseChannelAdapter):
    @property
    def channel_id(self) -> str:
        return "slack"

    @property
    def info(self) -> ChannelInfo:
        return ChannelInfo(id="slack", display_name="Slack")

    async def _do_connect(self) -> None:
        # establish websocket / API connection
        ...

    async def _do_send(self, content, peer_id, *, thread_id=None,
                       reply_to_id=None, attachments=None) -> str:
        # send message; return message ID
        return "slack-msg-id"

    def _do_subscribe(self):
        # return an async generator yielding Message objects
        async def _gen():
            ...
            yield message
        return _gen()

    async def _do_disconnect(self) -> None:
        # optional: close the websocket / API client
        ...
```

`channel_id`, `info`, `_do_connect`, `_do_send` and `_do_subscribe` are
abstract. Optional overrides:
- `_do_health_check()`: the default returns `True` while connected.
- `_do_disconnect()`: close your transport here (socket, client, background
  tasks). The default closes nothing.

`disconnect()` calls `_do_disconnect()` and then marks the adapter
disconnected, even if the close raised. A failing close is recorded on the
health monitor and re-raised. Through 0.2.0 there was no hook: `disconnect()`
only cleared the flag, so an adapter had to override `disconnect()` itself to
close anything (#6). Adapters that still override it keep working. The constructor takes
keyword-only `health_monitor=None` (a fresh `HealthMonitor` if omitted) and
`max_reconnect_attempts=5`.

### Reconnect backoff

`connect()` makes up to `max_reconnect_attempts` attempts (default 5, at least
1) and waits between them on the backoff schedule `[1, 5, 30, 60, 300]`
seconds, staying at 300 past the fifth. Each failure is recorded on the
`HealthMonitor`. It returns only once connected, and raises the last exception
if every attempt fails.

### Health recording

Every `connect()`, `send()`, and `health_check()` call records success or
failure on the adapter's `HealthMonitor`. Access it via `adapter.health_monitor`.

---

## ConnectionManager

```python
import asyncio
from nodus_channels import ChannelInfo, ChannelRegistry
from nodus_adapter_base import ConnectionManager

class DiscordAdapter(SlackAdapter):          # the class above, renamed
    @property
    def channel_id(self) -> str:
        return "discord"

    @property
    def info(self) -> ChannelInfo:
        return ChannelInfo(id="discord", display_name="Discord")

    async def _do_health_check(self) -> bool:
        return False                         # pretend the platform is unreachable

registry = ChannelRegistry()
registry.register(SlackAdapter())
registry.register(DiscordAdapter())

async def main():
    manager = ConnectionManager(registry)
    print(await manager.start_all())         # {'slack': True, 'discord': True}
    print(await manager.health_check_all())  # {'slack': True, 'discord': False}
    await manager.stop_all()

asyncio.run(main())
```

`start_all()` and `health_check_all()` run every adapter concurrently, so one
adapter retrying through its backoff does not hold up the others.

---

## Compatibility for adapter authors

Concrete adapters subclass `BaseChannelAdapter`; claw's six do. Through them,
the package makes two kinds of promise.

**What a subclass provides**, and the base class calls:

| Member | Signature |
|---|---|
| `channel_id` | property → `str` |
| `info` | property → `ChannelInfo` |
| `_do_connect` | `async () -> None`; raise to signal failure |
| `_do_send` | `async (content, peer_id, *, thread_id=None, reply_to_id=None, attachments=None) -> str` |
| `_do_subscribe` | `() -> AsyncIterator[Message]` |
| `_do_health_check` (optional) | `async () -> bool` |
| `_do_disconnect` (optional) | `async () -> None`; close the transport. Raise to signal a failed close |

**What a subclass relies on:**
- **Constructor:** the keyword-only arguments `health_monitor` and
  `max_reconnect_attempts`.
- **`connect()`** returns only once connected, or raises the last error.
- **`send()`** returns the message id, or re-raises.
- **`health_check()`** never raises.
- **`disconnect()`** calls `_do_disconnect()`, and always leaves the adapter
  disconnected.
- **Recording:** every `connect`, `send` and `health_check` outcome is recorded
  on `health_monitor`, and so is a failed `disconnect`.

**What counts as breaking:**

| Change | Effect on existing subclasses | Release |
|---|---|---|
| New optional hook with a default (as `_do_disconnect` was, #6) | None; they inherit the default | Compatible |
| New abstract member | They can't be instantiated until they implement it | Breaking |
| A `_do_*` signature changes, or a member is renamed | They stop matching what the base calls | Breaking |
| A promise above changes (as 0.2.0 changed `connect()`) | Code relying on the old behaviour misbehaves | Breaking |

Before 1.0, a compatible change takes a patch release (0.x.y → 0.x.y+1), as
`_do_disconnect` did in 0.2.1, and a breaking change takes a minor release
(0.x → 0.x+1). A breaking change's
CHANGELOG entry opens by saying what can break, as 0.2.0's does. Check claw's
adapters (`claw_discord`, `claw_slack`, ...) against any such change before
releasing it.

---

## Development

```bash
cd base
pip install -e ".[dev]"
pytest tests/ -q
```

---

## License

MIT — see [LICENSE](../LICENSE).
