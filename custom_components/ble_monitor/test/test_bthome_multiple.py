"""Tests for BTHome devices that send multiple measurements of the same type."""
import asyncio
from types import SimpleNamespace

import pytest
from ble_monitor.binary_sensor import BLEupdaterBinary
from ble_monitor.ble_parser import BleParser
from ble_monitor.const import BINARY_SENSOR_TYPES, SENSOR_TYPES
from ble_monitor.sensor import BLEupdater

CONFIG = {
    "period": 60,
    "devices": [],
    "use_median": False,
    "restore_state": False,
    "log_spikes": False,
}


def parse(objects):
    """Parse a BTHome V2 advertisement with the given objects."""
    service_data = bytes.fromhex("16D2FC40" + objects)
    payload = b"\x02\x01\x06" + bytes([len(service_data)]) + service_data
    report = bytes.fromhex("02010000A5808FE64854") + bytes([len(payload)]) + payload + b"\xCC"
    return BleParser().parse_raw_data(b"\x04\x3e" + bytes([len(report)]) + report)[0]


async def get_entities(updater_class, message):
    """Run an updater loop on the message and return the entities by name."""
    queue = asyncio.Queue()
    queue.put_nowait(message)
    queue.put_nowait(None)
    source = SimpleNamespace(async_q=queue)
    monitor = SimpleNamespace(dataqueue={"measuring": source, "binary": source}, config=CONFIG)
    entities = []
    await updater_class(monitor, entities.extend, "entry_id").async_run(None)
    return {entity.name.removesuffix(" 5448E68F80A5"): entity for entity in entities}


@pytest.mark.parametrize("objects, expected", [
    ("11011100", {"opening": 1, "opening 2": 0}),
    ("11001101", {"opening": 0, "opening 2": 1}),
    ("110111001101", {"opening": 1, "opening 2": 0, "opening 3": 1}),
    # Different object ids with the same type
    ("02CA0945E600", {"temperature": 25.06, "temperature 2": 23.0}),
    # Only the second button is pressed
    ("3A003A01", {"button 2": "press"}),
    ("3C01033C0205", {"dimmer": "rotate left", "steps": 3, "dimmer 2": "rotate right", "steps 2": 5}),
    ("0B021B005C02FBFFFF", {"power": 69.14, "power unit": "W", "power 2": -12.78, "power 2 unit": "W"}),
])
def test_parser(objects, expected):
    """The second and following measurements of the same type are numbered."""
    sensor_msg = parse(objects)
    common = {"rssi", "mac", "type", "packet", "firmware", "data", "local_name"}
    assert {key: value for key, value in sensor_msg.items() if key not in common} == expected


async def test_binary_sensors():
    """Every measurement gets its own binary sensor."""
    entities = await get_entities(BLEupdaterBinary, parse("11011100"))

    assert entities.keys() == {"ble opening", "ble opening 2"}
    assert len({entity.unique_id for entity in entities.values()}) == 2


async def test_sensors():
    """Every measurement gets its own sensor with its own value and unit."""
    entities = await get_entities(BLEupdater, parse("065E1F073E1D3C01033C0205"))

    assert entities["ble weight"].native_value == 80.3
    assert entities["ble weight"].native_unit_of_measurement == "kg"
    assert entities["ble weight 2"].native_value == 74.86
    assert entities["ble weight 2"].native_unit_of_measurement == "lbs"
    assert entities["ble dimmer"].native_value == "rotate left 3 steps"
    assert entities["ble dimmer 2"].native_value == "rotate right 5 steps"


@pytest.mark.parametrize("descriptions", [SENSOR_TYPES, BINARY_SENSOR_TYPES])
def test_numbered_descriptions_are_unique(descriptions):
    """The numbered sensors don't clash with other sensors."""
    numbered = [item for item in descriptions if item.key.split()[-1].isdigit()]
    for attribute in ("key", "unique_id"):
        values = [getattr(item, attribute) for item in descriptions]
        assert all(values.count(getattr(item, attribute)) == 1 for item in numbered)
