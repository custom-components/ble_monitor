"""Tests for the device tracker."""
from datetime import timedelta

from ble_monitor.device_tracker import BleScannerEntity
from pytest_homeassistant.common import (async_capture_events,
                                         async_fire_time_changed)

MAC = "AABBCCDDEEFF"
CONFIG = {
    "restore_state": False,
    "devices": [{"mac": MAC, "tracker_scan_interval": 20, "consider_home": 180}],
}


def make_tracker(hass):
    """Create a tracker."""
    tracker = BleScannerEntity(CONFIG, MAC)
    tracker.hass = hass
    tracker.entity_id = "device_tracker.test"
    tracker.ready_for_update = True
    return tracker


async def wait(hass, freezer, seconds):
    """Move the time forward."""
    freezer.tick(timedelta(seconds=seconds))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_state_only_changes_when_leaving(hass, freezer):
    """The tracker stays unchanged at home and goes away after the consider home interval."""
    tracker = make_tracker(hass)
    events = async_capture_events(hass, "state_changed")

    changed = set()
    for _ in range(30):
        await wait(hass, freezer, 21)
        tracker.data_update({"mac": MAC, "rssi": -50, "local_name": ""})
        tracker.async_schedule_update_ha_state(True)
        await hass.async_block_till_done()
        state = hass.states.get(tracker.entity_id)
        assert state.state == "home"
        changed.add(state.last_changed)

    assert len(changed) == 1
    assert len(events) == 30

    await wait(hass, freezer, 170)
    assert hass.states.get(tracker.entity_id).state == "home"
    await wait(hass, freezer, 15)
    assert hass.states.get(tracker.entity_id).state == "not_home"
    assert len(events) == 31


async def test_refresh_does_not_extend_consider_home(hass, freezer):
    """A refresh without a new packet doesn't keep the tracker at home for longer."""
    tracker = make_tracker(hass)
    tracker.data_update({"mac": MAC, "rssi": -50, "local_name": ""})
    await tracker.async_update_ha_state(True)

    await wait(hass, freezer, 170)
    await tracker.async_update_ha_state(True)
    assert hass.states.get(tracker.entity_id).state == "home"
    await wait(hass, freezer, 11)
    assert hass.states.get(tracker.entity_id).state == "not_home"


async def test_early_recheck_is_repeated(hass, freezer):
    """The tracker still goes away when a recheck runs too early."""
    tracker = make_tracker(hass)
    tracker.data_update({"mac": MAC, "rssi": -50, "local_name": ""})
    await tracker.async_update_ha_state(True)

    freezer.tick(timedelta(seconds=179))
    tracker.cancel_recheck()
    tracker.recheck_state()
    assert hass.states.get(tracker.entity_id).state == "home"
    await wait(hass, freezer, 2)
    assert hass.states.get(tracker.entity_id).state == "not_home"
