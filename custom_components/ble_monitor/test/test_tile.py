"""Tests for Tile trackers, which all send the same iBeacon UUID."""
from uuid import UUID

import pytest
from ble_monitor.ble_parser import BleParser
from ble_monitor.ble_parser.ibeacon import TILE_UUID

import ble_monitor

MACS = [bytes.fromhex(mac) for mac in ("E25FCBD82BBB", "ED86589E07A7")]
MAJOR_MINOR = [(11195, 4500), (1959, 11278)]


def parse(parser, index):
    """Parse the advertisement of one of the Tiles."""
    major, minor = MAJOR_MINOR[index]
    payload = (
        b"\x02\x01\x06\x1a\xff\x4c\x00\x02\x15" + TILE_UUID
        + major.to_bytes(2, "big") + minor.to_bytes(2, "big") + b"\xc5"
    )
    report = b"\x02\x01\x00\x01" + MACS[index][::-1] + bytes([len(payload)]) + payload + b"\xb6"
    return parser.parse_raw_data(bytes([0x04, 0x3E, len(report)]) + report)


@pytest.mark.parametrize("options", [{}, {"discovery": False, "sensor_whitelist": MACS}])
def test_tiles_are_identified_by_mac(options):
    """Every Tile is a separate device, with and without discovery."""
    parser = BleParser(**options)
    for index, mac in enumerate(MACS):
        sensor, _ = parse(parser, index)
        assert sensor["type"] == "Tile"
        assert sensor["mac"] == mac.hex().upper()
        assert "uuid" not in sensor
        assert (sensor["major"], sensor["minor"]) == MAJOR_MINOR[index]
        assert sensor["measured power"] == -59
        assert sensor["rssi"] == -74


def test_only_whitelisted_tile():
    """A Tile that isn't whitelisted is ignored when discovery is disabled."""
    parser = BleParser(discovery=False, sensor_whitelist=MACS[:1])
    assert parse(parser, 0)[0] is not None
    assert parse(parser, 1)[0] is None


@pytest.mark.parametrize("discovery", [True, False])
def test_tile_configured_by_uuid(discovery):
    """A Tile that is configured by UUID keeps working, with and without discovery."""
    config = {
        "active_scan": False,
        "devices": [{"uuid": str(UUID(bytes=TILE_UUID)), "track_device": True}],
        "discovery": discovery,
        "hci_interface": [0],
        "report_unknown": "Off",
    }
    dump = ble_monitor.HCIdump(config, {"binary": None, "measuring": None, "tracker": None})
    sensor, tracker = parse(dump.ble_parser, 0)
    assert sensor["type"] == "iBeacon"
    assert sensor["uuid"] == tracker["uuid"] == TILE_UUID.hex()
