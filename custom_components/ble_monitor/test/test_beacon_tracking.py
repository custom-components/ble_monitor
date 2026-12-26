"""Tests for beacons with extra data and for tracking devices by MAC address."""
from ble_monitor.ble_parser import BleParser

MAC = bytes.fromhex("AABBCCDDEEFF")
UUID = bytes(range(16))
IBEACON = b"\xff\x4c\x00\x02\x15" + UUID + b"\x00\x01\x00\x02\xc5"
UNKNOWN = b"\xff\x34\x12\x01"
MICHELIN_TOO_SHORT = b"\xff\x28\x08"
TELTONIKA_MALFORMED = b"\xff\x57\x07\x12\x01"
GOVEE_H5075 = bytes.fromhex("ff88ec0003519c6400")
UNKNOWN_SERVICE_DATA = b"\x16\x34\x12\x01\x02"
ATC = bytes.fromhex("161a18") + MAC + bytes.fromhex("00fa37550b9a40")
# Xiaomi lock attribute (0x100e) from a lock that doesn't support it
MALFORMED = bytes.fromhex("1695fe50509e0601") + MAC[::-1] + bytes.fromhex("0e100100")
SONOFF = bytes.fromhex(
    "043e2b020103011122334455661f0201021b05ffffee1bc878f64a4690dd5ad9e71f4e4177f011694babb7fe68ba"
)
SONOFF_MAC = bytes.fromhex("00005AD9E71F")


def parse(parser, *ad_structures):
    """Parse a legacy advertisement with the AD structures."""
    payload = b"".join(bytes([len(ad)]) + ad for ad in ad_structures)
    report = b"\x02\x01\x00\x00" + MAC[::-1] + bytes([len(payload)]) + payload + b"\xc4"
    return parser.parse_raw_data(bytes([0x04, 0x3E, len(report)]) + report)


def test_ibeacon_with_unknown_manufacturer_data():
    """An iBeacon is found before and after unknown manufacturer data."""
    for ad_structures in ((IBEACON, UNKNOWN), (UNKNOWN, IBEACON)):
        sensor, tracker = parse(BleParser(tracker_whitelist=[UUID]), *ad_structures)
        assert sensor["type"] == "iBeacon"
        assert tracker["uuid"] == UUID.hex()


def test_supported_sensor_is_preferred_over_ibeacon():
    """Sensor data still has priority over the iBeacon data."""
    for ad_structures in (
        (IBEACON, GOVEE_H5075), (GOVEE_H5075, IBEACON), (IBEACON, UNKNOWN, GOVEE_H5075)
    ):
        sensor, tracker = parse(BleParser(tracker_whitelist=[UUID]), *ad_structures)
        assert sensor["type"] == "H5072/H5075"
        assert tracker["uuid"] == UUID.hex()


def test_ibeacon_is_tracked_when_other_data_fails():
    """An iBeacon is tracked by UUID if a supported sensor gives no data or an error."""
    for other in (MICHELIN_TOO_SHORT, TELTONIKA_MALFORMED):
        for ad_structures in ((IBEACON, other), (other, IBEACON)):
            sensor, tracker = parse(BleParser(tracker_whitelist=[UUID]), *ad_structures)
            assert sensor is None
            assert tracker["uuid"] == UUID.hex()


def test_ibeacon_with_service_data():
    """An iBeacon is tracked by UUID if the report also has service data."""
    for ad_structures in (
        (IBEACON, UNKNOWN, UNKNOWN_SERVICE_DATA), (UNKNOWN_SERVICE_DATA, UNKNOWN, IBEACON)
    ):
        sensor, tracker = parse(BleParser(tracker_whitelist=[UUID]), *ad_structures)
        assert sensor["type"] == "iBeacon"
        assert tracker["uuid"] == UUID.hex()
    sensor, tracker = parse(BleParser(tracker_whitelist=[UUID]), IBEACON, ATC)
    assert sensor["type"] == "ATC"
    assert tracker["uuid"] == UUID.hex()


def test_ibeacon_tracked_by_mac():
    """An iBeacon can be tracked by its MAC address."""
    _, tracker = parse(BleParser(tracker_whitelist=[MAC]), IBEACON)
    assert tracker["is connected"] is True
    assert tracker["mac"] == MAC.hex().upper()
    # The tracker entity is selected by UUID when there is one
    assert "uuid" not in tracker


def test_tracking_with_malformed_sensor_data():
    """A device is tracked when its sensor data can't be parsed."""
    sensor, tracker = parse(BleParser(tracker_whitelist=[MAC]), MALFORMED)
    assert sensor is None
    assert tracker["is connected"] is True


def test_whitelisted_sonoff_without_discovery():
    """A Sonoff is whitelisted by the MAC address in its data, not the advertising one."""
    sensor, _ = BleParser(discovery=False, sensor_whitelist=[SONOFF_MAC]).parse_raw_data(SONOFF)
    assert sensor["mac"] == "00005AD9E71F"
    sensor, _ = BleParser(discovery=False, sensor_whitelist=[MAC]).parse_raw_data(SONOFF)
    assert sensor is None
