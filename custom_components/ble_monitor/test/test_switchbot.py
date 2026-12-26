"""The tests for the Switchbot ble_parser."""
import pytest
from ble_monitor.ble_parser import BleParser


class TestSwitchbot:
    """Tests for the Switchbot parser"""
    def test_meter_th_s1(self):
        """Test Switchbot parser for Meter TH S1."""
        data_string = "043e2802010401f269352207ce1c11071bc5d5a50200b89fe6114d22000da2cb0916000d54006400990ec7"
        data = bytes(bytearray.fromhex(data_string))
        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Switchbot"
        assert sensor_msg["type"] == "Meter TH S1"
        assert sensor_msg["mac"] == "CE07223569F2"
        assert sensor_msg["packet"] == "no packet id"
        assert sensor_msg["data"]
        assert sensor_msg["temperature"] == 25.0
        assert sensor_msg["humidity"] == 14
        assert sensor_msg["battery"] == 100
        assert sensor_msg["rssi"] == -57

    def test_meter_th_plus(self):
        """Test Switchbot parser for Meter TH plus."""
        data_string = "043e160201040122df7526f9c40a09163dfd6900640098a6ac"
        data = bytes(bytearray.fromhex(data_string))
        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Switchbot"
        assert sensor_msg["type"] == "Meter TH plus"
        assert sensor_msg["mac"] == "C4F92675DF22"
        assert sensor_msg["packet"] == "no packet id"
        assert sensor_msg["data"]
        assert sensor_msg["temperature"] == 24.0
        assert sensor_msg["humidity"] == 38
        assert sensor_msg["battery"] == 100
        assert sensor_msg["rssi"] == -84

    def test_meter_th_plus_neg_temp(self):
        """Test Switchbot parser for Meter TH plus with negative temperature."""
        data_string = "043e280201040122df7526f9c41c0201060EFF6909C4F92675DF22DC030096A909163DFD6900ba031938C7"
        data = bytes(bytearray.fromhex(data_string))
        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Switchbot"
        assert sensor_msg["type"] == "Meter TH plus"
        assert sensor_msg["mac"] == "C4F92675DF22"
        assert sensor_msg["packet"] == "no packet id"
        assert sensor_msg["data"]
        assert sensor_msg["temperature"] == -25.3
        assert sensor_msg["humidity"] == 56
        assert sensor_msg["battery"] == 58
        assert sensor_msg["rssi"] == -57

    @staticmethod
    def outdoor_meter_packet(payload):
        """Create an advertisement of a Switchbot Outdoor Meter."""
        payload = bytes.fromhex(payload)
        report = bytes.fromhex("020100015e1506046bc7") + bytes([len(payload)]) + payload + b"\xc4"
        return bytes([0x04, 0x3E, len(report)]) + report

    @pytest.mark.parametrize("man_spec_data, service_data, temperature, humidity", [
        ("ff0203981f00", "770064", 24.3, 31),
        ("f30209971e00", "7700e4", 23.9, 30),
        ("fe0202981f00", "770064", 24.2, 31),
        ("150208992000", "770064", 25.8, 32),
        ("7b0605051600", "774064", -5.5, 22),
        ("7c0601061600", "774064", -6.1, 22),
    ])
    def test_outdoor_meter(self, man_spec_data, service_data, temperature, humidity):
        """Test Switchbot parser for Outdoor Meter."""
        sensor_msg, _ = BleParser().parse_raw_data(self.outdoor_meter_packet(
            f"0201060fff6909c76b0406155e{man_spec_data}06163dfd{service_data}"
        ))

        assert sensor_msg["firmware"] == "Switchbot"
        assert sensor_msg["type"] == "Outdoor Meter"
        assert sensor_msg["mac"] == "C76B0406155E"
        assert sensor_msg["packet"] == "no packet id"
        assert sensor_msg["data"]
        assert sensor_msg["temperature"] == pytest.approx(temperature)
        assert sensor_msg["humidity"] == humidity
        assert sensor_msg["battery"] == 100
        assert sensor_msg["rssi"] == -60

    def test_outdoor_meter_separate_packets(self):
        """Test Outdoor Meter with manufacturer specific data and service data in separate packets."""
        man_spec_data = self.outdoor_meter_packet("0201060fff6909c76b0406155eff0203981f00")
        service_data = self.outdoor_meter_packet("06163dfd770064")
        ble_parser = BleParser()

        # The model is not known without the service data
        assert ble_parser.parse_raw_data(man_spec_data) == (None, None)

        sensor_msg, _ = ble_parser.parse_raw_data(service_data)
        assert sensor_msg["type"] == "Outdoor Meter"
        assert sensor_msg["battery"] == 100
        assert "temperature" not in sensor_msg

        sensor_msg, _ = ble_parser.parse_raw_data(man_spec_data)
        assert sensor_msg["type"] == "Outdoor Meter"
        assert sensor_msg["temperature"] == pytest.approx(24.3)
        assert sensor_msg["humidity"] == 31
        assert "battery" not in sensor_msg
