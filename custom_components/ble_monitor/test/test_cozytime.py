"""The tests for the CozyTime ble_parser."""
import pytest
from ble_monitor.ble_parser import BleParser


class TestCozyTime:
    """Tests for the CozyTime parser"""

    @staticmethod
    def parse(man_spec_data, mac="82380d9bf1e1", name=b"CT01"):
        """Parse an advertisement of a CozyTime CT01."""
        payload = bytes([len(man_spec_data) + 1]) + b"\xff" + man_spec_data
        if name:
            payload += bytes([len(name) + 1]) + b"\x09" + name
        report = b"\x02\x01\x00\x01" + bytes.fromhex(mac) + bytes([len(payload)]) + payload + b"\xc4"
        return BleParser().parse_raw_data(bytes([0x04, 0x3E, len(report)]) + report)[0]

    @pytest.mark.parametrize("man_spec_data, temperature, humidity", [
        ("82380d9bf1e100990244640004180c20", 26.5, 68),
        ("82380d9bf1e1009a0245640004180c28", 26.6, 69),
        ("82380d9bf1e1009b0244640004180c29", 26.7, 68),
        ("82380d9bf1e1009b0245640004180d0c", 26.7, 69),
        # Constructed data, temperature below zero
        ("82380d9bf1e100ee0044640004180c20", -16.2, 68),
    ])
    @pytest.mark.parametrize("name", [b"CT01", b""])
    def test_ct01(self, man_spec_data, temperature, humidity, name):
        """Test CozyTime parser for CT01."""
        sensor_msg = self.parse(bytes.fromhex(man_spec_data), name=name)

        assert sensor_msg["firmware"] == "CozyTime"
        assert sensor_msg["type"] == "CT01"
        assert sensor_msg["mac"] == "E1F19B0D3882"
        assert sensor_msg["packet"] == "no packet id"
        assert sensor_msg["data"]
        assert sensor_msg["temperature"] == temperature
        assert sensor_msg["humidity"] == humidity
        assert sensor_msg["battery"] == 100
        assert sensor_msg["rssi"] == -60

    def test_other_mac(self):
        """Test that data without the MAC address of the device is ignored."""
        assert self.parse(bytes.fromhex("82380d9bf1e100990244640004180c20"), mac="82380d9bf1e2") is None

    @pytest.mark.parametrize("man_spec_data", [
        "82380d9bf1e101990244640004180c20",
        "82380d9bf1e100990265640004180c20",
        "82380d9bf1e100990244650004180c20",
    ])
    def test_invalid_data(self, man_spec_data):
        """Test that invalid data is ignored (constructed data)."""
        assert self.parse(bytes.fromhex(man_spec_data)) is None
