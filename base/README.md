# nodus-adapter-base

**Abstract base class for [nodus-channels](https://github.com/Masterplanner25/nodus-channels) adapters.**

Provides the reconnect loop, health recording, and connection management
so concrete adapters (Slack, Discord, webhook, etc.) only implement the
three transport-specific methods.

> **Status:** v0.2.0 — published on [PyPI](https://pypi.org/project/nodus-adapter-base/).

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
```

`channel_id`, `info`, `_do_connect`, `_do_send` and `_do_subscribe` are
abstract. Optional overrides: `_do_health_check()` (default: `True` while
connected) and `disconnect()`, which by default only marks the adapter
disconnected; override it to close your transport. The constructor takes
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

## Development

```bash
cd base
pip install -e ".[dev]"
pytest tests/ -q
```

---

## License

MIT — see [LICENSE](../LICENSE).
