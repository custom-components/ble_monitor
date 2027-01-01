"""The tests for the Futula ble_parser."""
import pytest
from ble_monitor.ble_parser import BleParser

MAC = "cfe7172700dd"


def parse(parser, frame, mac=MAC):
    """Parse an advertisement of a Futula Kitchen Scale 5."""
    payload = b"\x03\x02\xf0\xff\x14\xff\x64\xff" + bytes.fromhex(MAC + frame)
    report = b"\x02\x01\x00\x01" + bytes.fromhex(mac)[::-1] + bytes([len(payload)]) + payload + b"\xc4"
    return parser.parse_raw_data(bytes([0x04, 0x3E, len(report)]) + report)[0]


class TestFutula:
    """Tests for the Futula parser"""

    @pytest.mark.parametrize("frame, weight, stabilized", [
        ("ca000000000000000401cf", 0, 0),
        # Constructed advertisements, with frames that are sent over a connection
        ("ca00008f00000000040140", 143, 0),
        ("ca00002c000000000400e2", 44, 1),
        ("ca00000c020000000400c0", 524, 1),
        ("ca000067040000000501ad", 1127, 0),
    ])
    def test_kitchen_scale_5(self, frame, weight, stabilized):
        """Test Futula parser for Kitchen Scale 5."""
        parser = BleParser()
        sensor_msg = parse(parser, frame)

        assert sensor_msg["firmware"] == "Futula"
        assert sensor_msg["type"] == "Kitchen Scale 5"
        assert sensor_msg["mac"] == "CFE7172700DD"
        assert sensor_msg["data"]
        assert sensor_msg["non-stabilized weight"] == weight
        assert sensor_msg.get("weight") == (weight if stabilized else None)
        assert sensor_msg["weight unit"] == "g"
        assert sensor_msg["stabilized"] == stabilized
        assert sensor_msg["rssi"] == -60
        # Repeated messages are filtered
        assert parse(parser, frame) is None

    @pytest.mark.parametrize("frame", [
        "0000000000000000000000",  # off
        "ca000117000000000401d9",  # weight is changing
        "ca00002c000000000400e3",  # invalid checksum
    ])
    def test_no_weight(self, frame):
        """Test messages without a valid weight."""
        assert parse(BleParser(), frame) is None

    def test_other_mac(self):
        """Test that data without the MAC address of the device is ignored."""
        assert parse(BleParser(), "ca00002c000000000400e2", mac="cfe7172700de") is None
