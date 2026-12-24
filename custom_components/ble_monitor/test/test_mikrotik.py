"""The tests for the Mikrotik ble_parser."""
import pytest
from ble_monitor.ble_parser import BleParser


class TestMikrotik:
    """Tests for the Mikrotik parser"""
    def test_mikrotik_tg_bt5_in(self):
        """Test Mikrotik TG-BT5-IN parser."""
        data_string = "043E2202010300DD7B146E2CDC1615FF4F09010010A90000FDFF010000806BE866000062D5"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Mikrotik"
        assert sensor_msg["type"] == "TG-BT5-IN"
        assert sensor_msg["mac"] == "DC2C6E147BDD"
        assert sensor_msg["packet"] == "no packet id"
        assert sensor_msg["data"]
        assert sensor_msg["version"] == 1
        assert sensor_msg["acceleration x"] == 0.0
        assert sensor_msg["acceleration y"] == -0.01171875
        assert sensor_msg["acceleration z"] == 0.00390625
        assert sensor_msg["acceleration"] == pytest.approx(0.01235264)
        assert sensor_msg["uptime"] == 6744171
        assert sensor_msg["battery"] == 98
        assert sensor_msg["switch"] == 0
        assert sensor_msg["tilt"] == 0
        assert sensor_msg["dropping"] == 0
        assert sensor_msg["impact"] == 0
        assert sensor_msg["impact x"] == 0
        assert sensor_msg["impact y"] == 0
        assert sensor_msg["impact z"] == 0
        assert sensor_msg["rssi"] == -43

    def test_mikrotik_tg_bt5_out(self):
        """Test Mikrotik TG-BT5-OUT parser."""
        data_string = "043E2202010300DD7B146E2CDC1615FF4F09010010A90000FDFF0100A1196BE866000062D5"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Mikrotik"
        assert sensor_msg["type"] == "TG-BT5-OUT"
        assert sensor_msg["mac"] == "DC2C6E147BDD"
        assert sensor_msg["packet"] == "no packet id"
        assert sensor_msg["data"]
        assert sensor_msg['temperature'] == 25.62890625
        assert sensor_msg["version"] == 1
        assert sensor_msg["acceleration x"] == 0.0
        assert sensor_msg["acceleration y"] == -0.01171875
        assert sensor_msg["acceleration z"] == 0.00390625
        assert sensor_msg["acceleration"] == pytest.approx(0.01235264)
        assert sensor_msg["uptime"] == 6744171
        assert sensor_msg["battery"] == 98
        assert sensor_msg["switch"] == 0
        assert sensor_msg["tilt"] == 0
        assert sensor_msg["dropping"] == 0
        assert sensor_msg["impact"] == 0
        assert sensor_msg["impact x"] == 0
        assert sensor_msg["impact y"] == 0
        assert sensor_msg["impact z"] == 0
        assert sensor_msg["rssi"] == -43

    def test_mikrotik_small_negative_acceleration(self):
        """Test that 0xFFFF is read as -1/256 (packet from issue #1437)."""
        data_string = "043E25020103004552186E2CDC1902010615FF4F0901002BBCFFFF0000000000805FBB01000045BD"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["type"] == "TG-BT5-IN"
        assert sensor_msg["acceleration x"] == -0.00390625
        assert sensor_msg["acceleration y"] == 0.0
        assert sensor_msg["acceleration z"] == 0.0
        assert sensor_msg["acceleration"] == 0.00390625
        assert sensor_msg["uptime"] == 113503
        assert sensor_msg["battery"] == 69

    def test_mikrotik_encrypted(self):
        """Test that encrypted Mikrotik advertisements are not decoded."""
        data_string = "043E25020103004552186E2CDC1902010615FF4F0901015E6D9B21C4F0873AD91264B8E57C30A9BD"
        data = bytes(bytearray.fromhex(data_string))

        ble_parser = BleParser(tracker_whitelist=[bytes.fromhex("DC2C6E185245")])
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg is None
        assert tracker_msg["is connected"] is True
