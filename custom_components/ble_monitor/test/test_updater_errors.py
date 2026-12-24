"""Tests that bad data or a failing adapter doesn't stop BLE monitor."""
import asyncio
import time
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from ble_monitor.binary_sensor import BLEupdaterBinary
from ble_monitor.const import DOMAIN
from ble_monitor.device_tracker import BLEupdaterTracker
from ble_monitor.sensor import BLEupdater
from pytest_homeassistant.common import MockConfigEntry

import ble_monitor

CONFIG = {
    "period": 60,
    "devices": [],
    "use_median": False,
    "restore_state": False,
    "log_spikes": False,
}
COMMON = {"packet": 1, "firmware": "test", "data": True, "rssi": -50}


async def run_updater(updater_class, messages):
    """Run an updater loop on the messages and return the entities by unique id."""
    queue = asyncio.Queue()
    for message in [*messages, None]:
        queue.put_nowait(message)
    source = SimpleNamespace(async_q=queue)
    monitor = SimpleNamespace(
        dataqueue={"measuring": source, "binary": source, "tracker": source}, config=CONFIG
    )
    entities = {}

    def add_entities(new_entities):
        entities.update({entity.unique_id: entity for entity in new_entities})

    await updater_class(monitor, add_entities, "entry_id").async_run(None)
    return entities


async def test_missing_reading_is_skipped(caplog):
    """A Chef iQ probe without a reading (None) doesn't affect the other readings."""
    entities = await run_updater(BLEupdater, [
        {**COMMON, "mac": "D938362E3373", "type": "CQ60", "meat temperature": None, "battery": 99}
    ])
    states = [entity.native_value for entity in entities.values()]
    assert 99 in states
    assert "Error processing data" not in caplog.text


async def test_unknown_remote_button_is_skipped(caplog):
    """An unknown button of a Yeelight remote is parsed as None."""
    entities = await run_updater(BLEupdater, [
        {**COMMON, "mac": "AABBCCDDEEFF", "type": "YLYK01YL", "remote": None, "button": "single press"}
    ])
    assert entities
    assert "Error processing data" not in caplog.text


@pytest.mark.parametrize("updater_class, good", [
    (BLEupdater, {"type": "BTHome", "temperature": 21.0}),
    (BLEupdaterBinary, {"type": "BTHome", "opening": 1}),
    (BLEupdaterTracker, {"is connected": True}),
])
async def test_updater_continues_after_error(updater_class, good, caplog):
    """A message that can't be processed doesn't stop the updater."""
    entities = await run_updater(updater_class, [
        {"mac": "112233445566"},
        {**COMMON, "mac": "AABBCCDDEEFF", **good},
    ])
    assert "Error processing data" in caplog.text
    assert any("AABBCCDDEEFF" in unique_id for unique_id in entities)


async def test_migrate_entry_from_version_4(hass):
    """A version 4 config entry is migrated to version 5."""
    entry = MockConfigEntry(domain=DOMAIN, version=4, options={})
    entry.add_to_hass(hass)
    assert await ble_monitor.async_migrate_entry(hass, entry)
    assert entry.version == 5
    assert entry.options["bt_auto_restart"] is False


def test_scanner_survives_reset_of_unknown_adapter():
    """Resetting an adapter that wasn't found at startup doesn't stop the thread."""
    config = {
        "hci_interface": [7],
        "bt_interface": ["AA:BB:CC:DD:EE:FF"],
        "active_scan": False,
        "report_unknown": "Off",
        "devices": [],
        "discovery": True,
        "bt_auto_restart": True,
    }
    with patch.object(ble_monitor.aiobs, "create_bt_socket", side_effect=OSError), \
            patch.object(ble_monitor, "BT_INTERFACES", {}), \
            patch.object(ble_monitor, "reset_bluetooth") as reset:
        dump = ble_monitor.HCIdump(config, {"binary": None, "measuring": None, "tracker": None})
        dump.last_bt_reset = time.monotonic() - 61
        dump.start()
        deadline = time.monotonic() + 5
        while not (dump._event_loop and dump._event_loop.is_running()) and time.monotonic() < deadline:
            if not dump.is_alive():
                break
            time.sleep(0.01)
        alive = dump.is_alive()
        if alive:
            dump.join()
    assert alive
    reset.assert_called_once_with(7)
