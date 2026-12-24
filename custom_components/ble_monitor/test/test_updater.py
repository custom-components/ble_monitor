"""Tests for the entity updaters with parsed advertisements."""
import asyncio
from types import SimpleNamespace

import pytest
from ble_monitor.binary_sensor import BLEupdaterBinary
from ble_monitor.ble_parser import BleParser
from ble_monitor.const import (CONF_LOG_SPIKES, CONF_MEASUREMENT_UPDATE,
                               CONF_PERIOD, CONF_RESTORE_STATE,
                               CONF_USE_MEDIAN)
from ble_monitor.sensor import BLEupdater
from homeassistant.const import CONF_DEVICES

H5051_ADV = "043e1902010400aabb615960e30d0cff88ec00ba0af90f63020101b7"
CONFIG = {
    CONF_DEVICES: [],
    CONF_LOG_SPIKES: False,
    CONF_MEASUREMENT_UPDATE: "periodic",
    CONF_PERIOD: 60,
    CONF_RESTORE_STATE: False,
    CONF_USE_MEDIAN: False,
}


async def run_updater(hass, updater_class, queue_name, data_string):
    """Let an updater process one advertisement and return the entities it added."""
    sensor_msg, _ = BleParser().parse_raw_data(bytes.fromhex(data_string))
    queue = asyncio.Queue()
    monitor = SimpleNamespace(
        config=CONFIG, dataqueue={queue_name: SimpleNamespace(async_q=queue)}
    )
    entities = []
    updater = updater_class(monitor, entities.extend, "entry_id")
    queue.put_nowait(sensor_msg)
    queue.put_nowait(None)
    assert await updater.async_run(hass) is True
    return entities


@pytest.mark.parametrize(
    ("updater_class", "queue_name", "expected"),
    [
        (BLEupdater, "measuring", ["temperature", "humidity", "battery", "rssi"]),
        (BLEupdaterBinary, "binary", []),
    ],
)
async def test_govee_h5051(hass, updater_class, queue_name, expected):
    """The updaters know the entities of the H5051 and keep running."""
    entities = await run_updater(hass, updater_class, queue_name, H5051_ADV)
    assert [entity.entity_description.key for entity in entities] == expected
