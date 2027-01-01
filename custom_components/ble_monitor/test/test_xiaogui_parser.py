"""The tests for the Xiaogui ble_parser."""
from ble_monitor.ble_parser import BleParser


class TestXiaogui:
    """Tests for the Xiaogui parser"""
    def test_xiaogui_tzc4_stab(self):
        """Test Xiaogui parser for Xiaogui TZC4 (stabilized weight)."""
        data_string = "043e1d0201030094e0e5295a5f1110ffc0a30276138b0002215f5a29e5e094bd"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaogui"
        assert sensor_msg["type"] == "TZC4"
        assert sensor_msg["mac"] == "5F5A29E5E094"
        assert sensor_msg["packet"] == 41761
        assert sensor_msg["data"]
        assert sensor_msg["non-stabilized weight"] == 63.0
        assert sensor_msg["weight"] == 63.0
        assert sensor_msg["impedance"] == 500.3
        assert sensor_msg["stabilized"] == 1
        assert sensor_msg["rssi"] == -67

    def test_xiaogui_tzc4_non_stab(self):
        """Test Xiaogui parser for Xiaogui TZC4 (not stabilized weight)."""
        data_string = "043e1d0201030094e0e5295a5f1110ffc05d008c00000002205f5a29e5e094bf"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaogui"
        assert sensor_msg["type"] == "TZC4"
        assert sensor_msg["mac"] == "5F5A29E5E094"
        assert sensor_msg["packet"] == 23840
        assert sensor_msg["data"]
        assert sensor_msg["non-stabilized weight"] == 14.0
        assert "weight" not in sensor_msg
        assert "impedance" not in sensor_msg
        assert sensor_msg["stabilized"] == 0
        assert sensor_msg["rssi"] == -65

    def test_xiaogui_maxxmee_qjj_stab(self):
        """Test Xiaogui parser for MaxxMee Mod QJ-J (stabilized weight)."""
        data_string = "043e1d0201030094e0e5295a5f1110ffc07d2c4700000a01255f5a29e5e094bd"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaogui"
        assert sensor_msg["type"] == "QJ-J"
        assert sensor_msg["mac"] == "5F5A29E5E094"
        assert sensor_msg["packet"] == 32037
        assert sensor_msg["data"]
        assert sensor_msg["non-stabilized weight"] == 113.35
        assert sensor_msg["weight"] == 113.35
        assert sensor_msg["stabilized"] == 1
        assert sensor_msg["rssi"] == -67

    def test_xiaogui_maxxmee_qjj_non_stab(self):
        """Test Xiaogui parser for MaxxMee Mod QJ-J (not stabilized weight)."""
        data_string = "043e1d0201030094e0e5295a5f1110ffc024000000000a01245f5a29e5e094bd"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaogui"
        assert sensor_msg["type"] == "QJ-J"
        assert sensor_msg["mac"] == "5F5A29E5E094"
        assert sensor_msg["packet"] == 9252
        assert sensor_msg["data"]
        assert sensor_msg["non-stabilized weight"] == 0.0
        assert "weight" not in sensor_msg
        assert "impedance" not in sensor_msg
        assert sensor_msg["stabilized"] == 0
        assert sensor_msg["rssi"] == -67

    def test_xiaogui_hd02_non_stab(self):
        """Test Xiaogui parser for HD02 (not stabilized weight)."""
        ble_parser = BleParser()
        # The frame counter is always 0, so every change of the weight should be processed
        for payload, weight in [
            ("10ffc00008bb00000a1104c0ff0014d056", 22.35),
            ("10ffc00008cf00000a1104c0ff0014d056", 22.55),
            ("10ffc000087000000a1104c0ff0014d056", 21.6),
            ("10ffc000000000000a1104c0ff0014d056", 0.0),
        ]:
            data = bytes.fromhex("043e1d0201030056d01400ffc011" + payload + "bd")
            sensor_msg, _ = ble_parser.parse_raw_data(data)

            assert sensor_msg["firmware"] == "Xiaogui"
            assert sensor_msg["type"] == "HD02"
            assert sensor_msg["mac"] == "C0FF0014D056"
            assert sensor_msg["data"]
            assert sensor_msg["non-stabilized weight"] == weight
            assert "weight" not in sensor_msg
            assert sensor_msg["stabilized"] == 0
            assert sensor_msg["rssi"] == -67
            # Repeated messages are filtered
            assert ble_parser.parse_raw_data(data)[0] is None

    def test_xiaogui_hd02_stab(self):
        """Test Xiaogui parser for HD02 (stabilized weight, constructed data)."""
        data = bytes.fromhex("043e1d0201030056d01400ffc01110ffc00008cf00000a1105c0ff0014d056bd")
        sensor_msg, _ = BleParser().parse_raw_data(data)

        assert sensor_msg["type"] == "HD02"
        assert sensor_msg["non-stabilized weight"] == 22.55
        assert sensor_msg["weight"] == 22.55
        assert sensor_msg["stabilized"] == 1
