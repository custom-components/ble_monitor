"""Tests for the device tracker."""
from datetime import timedelta

import pytest
from ble_monitor.const import DOMAIN
from ble_monitor.device_tracker import BleScannerEntity
from homeassistant.core import State
from homeassistant.helpers import entity_registry
from homeassistant.util import dt
from pytest_homeassistant.common import (MockEntityPlatform,
                                         async_capture_events,
                                         async_fire_time_changed,
                                         mock_restore_cache)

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


async def add_tracker(hass, restore_state):
    """Add a tracker to Home Assistant."""
    tracker = BleScannerEntity({**CONFIG, "restore_state": restore_state}, MAC)
    # Trackers are disabled by default
    entity_registry.async_get(hass).async_get_or_create(
        "device_tracker", DOMAIN, tracker.unique_id, suggested_object_id="test", disabled_by=None
    )
    await MockEntityPlatform(
        hass, domain="device_tracker", platform_name=DOMAIN
    ).async_add_entities([tracker])
    return tracker


async def test_restored_tracker_goes_away(hass, freezer):
    """A restored tracker goes away when the device is not seen after a restart."""
    last_seen = dt.now() - timedelta(seconds=60)
    mock_restore_cache(hass, [State("device_tracker.test", "home", {"last_seen": last_seen.isoformat()})])
    await add_tracker(hass, True)

    await wait(hass, freezer, 110)
    assert hass.states.get("device_tracker.test").state == "home"
    await wait(hass, freezer, 11)
    assert hass.states.get("device_tracker.test").state == "not_home"


@pytest.mark.parametrize("restore_state", [True, False])
async def test_renamed_tracker_goes_away(hass, freezer, restore_state):
    """A tracker still goes away when its entity id is changed."""
    tracker = await add_tracker(hass, restore_state)
    tracker.data_update({"mac": MAC, "rssi": -50, "local_name": ""})
    await tracker.async_update_ha_state(True)

    await wait(hass, freezer, 60)
    entity_registry.async_get(hass).async_update_entity(
        "device_tracker.test", new_entity_id="device_tracker.renamed"
    )
    await wait(hass, freezer, 110)
    assert hass.states.get("device_tracker.renamed").state == "home"
    await wait(hass, freezer, 11)
    assert hass.states.get("device_tracker.renamed").state == "not_home"
