"""The tests for the UNI-T ble_parser."""
import pytest
from ble_monitor.ble_parser import BleParser


class TestUniT:
    """Tests for the UNI-T parser"""

    @staticmethod
    def parse(man_spec_data):
        """Parse an advertisement of an UNI-T UT363BT."""
        payload = b"\x03\xff\x12\xff" + bytes([len(man_spec_data) + 1]) + b"\xff" + man_spec_data
        report = bytes.fromhex("02010000814c08f6c140") + bytes([len(payload)]) + payload + b"\xc4"
        return BleParser().parse_raw_data(bytes([0x04, 0x3E, len(report)]) + report)[0]

    @pytest.mark.parametrize("man_spec_data, speed", [
        (b"\xaa\xbb\x10\x057  0.00M/S40\x80\x04b", 0.0),
        (b"\xaa\xbb\x10\x057  1.40M/S50\x80\x04h", 1.4),
        (b"\xaa\xbb\x10\x057  2.10M/S50\x80\x04f", 2.1),
        (b"\xaa\xbb\x10\x057  1.17M/S50\x80\x04l", 1.17),
        (b"\xaa\xbb\x10\x057  4.88M/S50\x80\x04w", 4.88),
        (b"\xaa\xbb\x10\x057  2.68M/S50\x80\x04s", 2.68),
        (b"\xaa\xbb\x10\x057  4.77M/S50\x80\x04u", 4.77),
    ])
    def test_ut363bt(self, man_spec_data, speed):
        """Test UNI-T parser for UT363BT."""
        sensor_msg = self.parse(man_spec_data)

        assert sensor_msg["firmware"] == "UNI-T"
        assert sensor_msg["type"] == "UT363BT"
        assert sensor_msg["mac"] == "40C1F6084C81"
        assert sensor_msg["packet"] == "no packet id"
        assert sensor_msg["data"]
        assert sensor_msg["speed"] == speed
        assert sensor_msg["rssi"] == -60

    def test_ut363bt_invalid_checksum(self):
        """Test UNI-T parser for UT363BT with an invalid checksum."""
        assert self.parse(b"\xaa\xbb\x10\x057  1.41M/S50\x80\x04h") is None

    def test_ut363bt_no_number(self):
        """Test UNI-T parser for UT363BT without a valid number (constructed data)."""
        data = b"\xaa\xbb\x10\x057    OLM/S50\x80"
        assert self.parse(data + sum(data).to_bytes(2, "big")) is None
