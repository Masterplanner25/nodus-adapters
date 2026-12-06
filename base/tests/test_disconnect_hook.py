"""#6: `disconnect()` closes the transport through a `_do_disconnect` hook."""
import pytest
from nodus_channels import ChannelInfo, ChannelRegistry

from nodus_adapter_base import BaseChannelAdapter, ConnectionManager


class Transport:
    def __init__(self, fail_on_close=False):
        self.open = False
        self.fail_on_close = fail_on_close


class NoHookAdapter(BaseChannelAdapter):
    """Written before the hook existed: every hook but _do_disconnect."""

    def __init__(self, channel_id="hook", *, fail_on_close=False):
        super().__init__()
        self._id = channel_id
        self.transport = Transport(fail_on_close)

    @property
    def channel_id(self):
        return self._id

    @property
    def info(self):
        return ChannelInfo(id=self._id, display_name=self._id)

    async def _do_connect(self):
        self.transport.open = True

    async def _do_send(self, content, peer_id, **kwargs):
        return "id"

    def _do_subscribe(self):
        raise NotImplementedError


class HookAdapter(NoHookAdapter):
    """Implements the hooks the class docstring lists, _do_disconnect included."""

    async def _do_disconnect(self):
        if self.transport.fail_on_close:
            raise RuntimeError("close failed")
        self.transport.open = False


class OverridesDisconnect(HookAdapter):
    """The pre-#6 workaround, as claw's adapters do it: override disconnect()
    entirely and clear the private flag."""

    async def disconnect(self):
        self.transport.open = False
        self._connected = False


@pytest.mark.asyncio
async def test_disconnect_closes_the_transport_through_the_hook():
    adapter = HookAdapter()
    await adapter.connect()
    assert adapter.transport.open and await adapter.health_check() is True
    await adapter.disconnect()
    # Through 0.2.0: health_check False, transport still open.
    assert adapter.transport.open is False
    assert await adapter.health_check() is False


@pytest.mark.asyncio
async def test_a_failing_close_still_marks_the_adapter_disconnected_and_raises():
    adapter = HookAdapter(fail_on_close=True)
    await adapter.connect()
    with pytest.raises(RuntimeError, match="close failed"):
        await adapter.disconnect()
    assert adapter.health_monitor.snapshot("hook").last_error == "disconnect failed: close failed"
    assert await adapter.health_check() is False


@pytest.mark.asyncio
async def test_the_default_hook_does_nothing():
    adapter = NoHookAdapter()
    await adapter.connect()
    await adapter.disconnect()
    assert adapter.transport.open is True     # nothing to close by default
    assert await adapter.health_check() is False


@pytest.mark.asyncio
async def test_an_adapter_that_overrides_disconnect_keeps_working():
    adapter = OverridesDisconnect()
    await adapter.connect()
    await adapter.disconnect()
    assert adapter.transport.open is False
    assert await adapter.health_check() is False


@pytest.mark.asyncio
async def test_stop_all_closes_every_transport_even_when_one_close_fails():
    registry = ChannelRegistry()
    good, bad = HookAdapter("good"), HookAdapter("bad", fail_on_close=True)
    registry.register(bad)
    registry.register(good)
    manager = ConnectionManager(registry)
    assert await manager.start_all() == {"bad": True, "good": True}
    await manager.stop_all()
    assert good.transport.open is False
    assert await manager.health_check_all() == {"bad": False, "good": False}
