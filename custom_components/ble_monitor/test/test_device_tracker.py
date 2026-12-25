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


async def test_state_only_changes_when_leaving(hass, freezer):
    """The tracker stays unchanged at home and goes away after the consider home interval."""
    tracker = BleScannerEntity(CONFIG, MAC)
    tracker.hass = hass
    tracker.entity_id = "device_tracker.test"
    tracker.ready_for_update = True
    events = async_capture_events(hass, "state_changed")

    async def wait(seconds):
        freezer.tick(timedelta(seconds=seconds))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()

    changed = set()
    for _ in range(30):
        await wait(21)
        tracker.data_update({"mac": MAC, "rssi": -50, "local_name": ""})
        tracker.async_schedule_update_ha_state(True)
        await hass.async_block_till_done()
        state = hass.states.get(tracker.entity_id)
        assert state.state == "home"
        changed.add(state.last_changed)

    assert len(changed) == 1
    assert len(events) == 30

    await wait(170)
    assert hass.states.get(tracker.entity_id).state == "home"
    await wait(15)
    assert hass.states.get(tracker.entity_id).state == "not_home"
    assert len(events) == 31
