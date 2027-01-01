"""The tests for the Victron ble_parser."""
import pytest
from ble_monitor.ble_parser import BleParser

MAC = bytes.fromhex("e774bb073082")


def parse(parser, data):
    """Parse an advertisement of a Victron device."""
    payload = bytes([len(data) // 2 + 3]) + b"\xff\xe1\x02" + bytes.fromhex(data)
    report = b"\x02\x01\x00\x01" + MAC[::-1] + bytes([len(payload)]) + payload + b"\xc4"
    return parser.parse_raw_data(bytes([0x04, 0x3E, len(report)]) + report)[0]


@pytest.mark.parametrize("data, key, expected", [
    (
        "100242a0016207adceb37b605d7e0ee21b24df5c",
        "adeccb947395801a4dd45a2eaa44bf17",
        {
            "type": "Victron Solar Charger", "packet": 1890,
            "voltage": 13.88, "current": 1.4, "energy": 0.03, "power": 19, "power unit": "W",
        },
    ),
    (
        "100289a302b040af925d09a4d89aa0128bdef48c6298a9",
        "aff4d0995b7d1e176c0c33ecb9e70dcd",
        {"type": "Victron Battery Monitor", "packet": 16560, "voltage": 12.53, "current": 0, "battery": 50},
    ),
])
def test_victron(data, key, expected):
    """Test Victron parser."""
    parser = BleParser(aeskeys={MAC: bytes.fromhex(key)}, filter_duplicates=True)

    assert parse(parser, data) == {
        **expected, "firmware": "Victron", "mac": "E774BB073082", "data": True, "rssi": -60, "local_name": "",
    }
    # Repeated messages are filtered
    assert parse(parser, data) is None


@pytest.mark.parametrize("aeskeys, message", [
    ({}, "No encryption key"),
    ({MAC: bytes(16)}, "Wrong encryption key"),
])
def test_victron_key(aeskeys, message, caplog):
    """Test messages without the correct key, sent by a SmartSolar MPPT 100/30."""
    parser = BleParser(aeskeys=aeskeys)
    assert parse(parser, "100256a001e737c22e979dbfd2d25137e52aa212") is None
    assert message in caplog.text
