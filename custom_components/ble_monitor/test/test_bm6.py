"""The tests for the BM6 ble_parser."""
import pytest
from ble_monitor.ble_parser import BleParser
from ble_monitor.ble_parser.bm6 import BM6_KEY
from Cryptodome.Cipher import AES

MAC = "50547b010203"


def parse(data, mac=MAC):
    """Parse an advertisement with encrypted data of a BM6."""
    encrypted = AES.new(BM6_KEY, AES.MODE_CBC, iv=bytes(16)).encrypt(bytes.fromhex(data))
    payload = b"\x02\x01\x06\x03\x02\xf0\xff\x11\xff" + encrypted
    report = b"\x02\x01\x00\x01" + bytes.fromhex(mac)[::-1] + bytes([len(payload)]) + payload + b"\xc4"
    return BleParser().parse_raw_data(bytes([0x04, 0x3E, len(report)]) + report)[0]


class TestBM6:
    """Tests for the BM6 parser"""

    @pytest.mark.parametrize("data, battery", [
        # Data of real devices, with another MAC address
        ("05012901020000000108", 41),
        ("05476402020000000108", 100),
        ("05496402020000000108", 100),
    ])
    def test_bm6(self, data, battery):
        """Test BM6 parser."""
        sensor_msg = parse(MAC + data)

        assert sensor_msg["firmware"] == "BM6"
        assert sensor_msg["type"] == "BM6"
        assert sensor_msg["mac"] == "50547B010203"
        assert sensor_msg["packet"] == "no packet id"
        assert sensor_msg["data"]
        assert sensor_msg["battery"] == battery
        assert sensor_msg["rssi"] == -60

    def test_other_device(self):
        """Test that data of another device is ignored."""
        assert parse(MAC + "05012901020000000108", mac="50547b010204") is None

    def test_invalid_battery(self):
        """Test that an invalid battery percentage is ignored."""
        assert parse(MAC + "05016501020000000108") is None
