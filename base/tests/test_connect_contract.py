"""`connect()` connects or raises; `start_all()` reports what happened (#2).

`connect()` iterated over the backoff table sliced to `max_reconnect_attempts`,
so with 0 it made no attempt and with more than 5 it stopped after five
failures without raising. Either way it returned as if connected, and
`ConnectionManager.start_all()` reported the channel `True`. `start_all()` was
also documented as concurrent and awaited each adapter in turn.
"""
import asyncio

import pytest

from nodus_channels import ChannelInfo, ChannelRegistry
from nodus_adapter_base import BaseChannelAdapter, ConnectionManager


class _Adapter(BaseChannelAdapter):
    def __init__(self, channel="flaky", fail_times=0, on_connect=None, **kw):
        super().__init__(**kw)
        self._channel = channel
        self._fail_times = fail_times
        self._on_connect = on_connect
        self.attempts = 0

    @property
    def channel_id(self):
        return self._channel

    @property
    def info(self):
        return ChannelInfo(id=self._channel, display_name=self._channel)

    async def _do_connect(self):
        self.attempts += 1
        if self._on_connect is not None:
            await self._on_connect()
        if self.attempts <= self._fail_times:
            raise ConnectionError(f"attempt {self.attempts} failed")

    async def _do_send(self, content, peer_id, **kwargs):
        return "id"

    def _do_subscribe(self):
        async def _gen():
            if False:
                yield
        return _gen()


@pytest.fixture
def slept(monkeypatch):
    """Record backoff delays instead of waiting them out."""
    delays = []

    async def fake_sleep(seconds, *args, **kwargs):
        delays.append(seconds)

    monkeypatch.setattr("nodus_adapter_base.adapter.asyncio.sleep", fake_sleep)
    return delays


# closes: #2
async def test_more_attempts_than_backoff_delays_still_raises(slept):
    adapter = _Adapter(fail_times=99, max_reconnect_attempts=7)
    with pytest.raises(ConnectionError, match="attempt 7"):
        await adapter.connect()
    assert adapter.attempts == 7
    assert slept == [1.0, 5.0, 30.0, 60.0, 300.0, 300.0]  # last delay repeats
    assert adapter._connected is False


# closes: #2
def test_zero_attempts_is_refused_at_construction():
    with pytest.raises(ValueError, match="at least 1"):
        _Adapter(max_reconnect_attempts=0)


async def test_one_attempt_raises_without_waiting(slept):
    adapter = _Adapter(fail_times=1, max_reconnect_attempts=1)
    with pytest.raises(ConnectionError):
        await adapter.connect()
    assert adapter.attempts == 1
    assert slept == []


async def test_a_retry_that_succeeds_connects(slept):
    adapter = _Adapter(fail_times=2, max_reconnect_attempts=5)
    await adapter.connect()
    assert adapter._connected is True
    assert adapter.attempts == 3
    assert slept == [1.0, 5.0]


# closes: #2
async def test_start_all_reports_a_channel_that_never_connected_as_false(slept):
    registry = ChannelRegistry()
    registry.register(_Adapter("down", fail_times=99, max_reconnect_attempts=6))
    registry.register(_Adapter("up"))
    assert await ConnectionManager(registry).start_all() == {"down": False, "up": True}


# closes: #2
async def test_start_all_connects_adapters_concurrently():
    """Each adapter's connect waits until both have started.

    Awaited one at a time, the first never sees the second start and times
    out, so it reports False.
    """
    started = 0
    both = asyncio.Event()

    async def rendezvous():
        nonlocal started
        started += 1
        if started == 2:
            both.set()
        await asyncio.wait_for(both.wait(), timeout=1.0)

    registry = ChannelRegistry()
    registry.register(_Adapter("a", on_connect=rendezvous, max_reconnect_attempts=1))
    registry.register(_Adapter("b", on_connect=rendezvous, max_reconnect_attempts=1))
    assert await ConnectionManager(registry).start_all() == {"a": True, "b": True}
