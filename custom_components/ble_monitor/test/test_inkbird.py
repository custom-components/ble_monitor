"""The tests for the Inkbird ble_parser."""
import pytest
from ble_monitor.ble_parser import BleParser
from ble_monitor.ble_parser.inkbird import crc16_modbus


class TestInkbird:
    """Tests for the Inkbird parser"""
    def test_inkbird_iBBQ_1_probes(self):
        """Test Inkbird parser for Inkbird iBBQ with 1 probe."""
        data_string = "043e2102010000d7652e9aec28150201060302f0ff0dff0000000028ec9a2e65d7f000b5"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Inkbird"
        assert sensor_msg["type"] == "iBBQ-1"
        assert sensor_msg["mac"] == "28EC9A2E65D7"
        assert sensor_msg["packet"] == "no packet id"
        assert sensor_msg["data"]
        assert sensor_msg["temperature probe 1"] == 24.0
        assert sensor_msg["rssi"] == -75

    def test_inkbird_iBBQ_2_probes(self):
        """Test Inkbird parser for Inkbird iBBQ with 2 probes."""
        data_string = "043e23020100007bf4abb51434170201060302f0ff0fff000000003414b5abf47bc800d200e5"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Inkbird"
        assert sensor_msg["type"] == "iBBQ-2"
        assert sensor_msg["mac"] == "3414B5ABF47B"
        assert sensor_msg["packet"] == "no packet id"
        assert sensor_msg["data"]
        assert sensor_msg["temperature probe 1"] == 20.0
        assert sensor_msg["temperature probe 2"] == 21.0
        assert sensor_msg["rssi"] == -27

    def test_inkbird_iBBQ_2_probes_one_disconnected(self):
        """Test Inkbird parser for Inkbird iBBQ with 2 probes, of which one is not connected."""
        data_string = "043e23020100007bf4abb51434170201060302f0ff0fff000000003414b5abf47bc800f6ffe5"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Inkbird"
        assert sensor_msg["type"] == "iBBQ-2"
        assert sensor_msg["mac"] == "3414B5ABF47B"
        assert sensor_msg["temperature probe 1"] == 20.0
        assert sensor_msg["temperature probe 2"] == 0

    def test_inkbird_iBBQ_4_probes(self):
        """Test Inkbird parser for Inkbird iBBQ with 4 probes."""
        data_string = "043e27020100001e6771c1e2a81b0201060302f0ff13ff00000000a8e2c171671e0000000000000000c2"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Inkbird"
        assert sensor_msg["type"] == "iBBQ-4"
        assert sensor_msg["mac"] == "A8E2C171671E"
        assert sensor_msg["packet"] == "no packet id"
        assert sensor_msg["data"]
        assert sensor_msg["temperature probe 1"] == 0
        assert sensor_msg["temperature probe 2"] == 0
        assert sensor_msg["temperature probe 3"] == 0
        assert sensor_msg["temperature probe 4"] == 0
        assert sensor_msg["rssi"] == -62

    def test_inkbird_iBBQ_6_probes(self):
        """Test Inkbird parser for Inkbird iBBQ with 6 probes."""
        data_string = "043e480d01130001593535d793180100ff7fa30000000000000000002e0201060302F0FF17FF000000001893D7353559D200F6FFF6FFF6FFF6FFF6FF050969424251051218003801020A00"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Inkbird"
        assert sensor_msg["type"] == "iBBQ-6"
        assert sensor_msg["mac"] == "1893D7353559"
        assert sensor_msg["packet"] == "no packet id"
        assert sensor_msg["data"]
        assert sensor_msg["temperature probe 1"] == 21.0
        assert sensor_msg["temperature probe 2"] == 0
        assert sensor_msg["temperature probe 3"] == 0
        assert sensor_msg["temperature probe 4"] == 0
        assert sensor_msg["rssi"] == -93

    def test_inkbird_IBS_TH(self):
        """Test Inkbird parser for Inkbird IBS-TH."""
        data_string = "043e1c020104007a63000842491004097370730aff9c08f41000ba4e6408cc"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Inkbird"
        assert sensor_msg["type"] == "IBS-TH"
        assert sensor_msg["mac"] == "49420800637A"
        assert sensor_msg["packet"] == "no packet id"
        assert sensor_msg["data"]
        assert sensor_msg["temperature"] == 22.04
        assert sensor_msg["humidity"] == 43.4
        assert sensor_msg["battery"] == 100
        assert sensor_msg["rssi"] == -52

    def test_inkbird_IBS_TH_external(self):
        """Test Inkbird parser for Inkbird IBS-TH external probe."""
        data_string = "043e1c020104007a63000842491004097370730aff3b0af815018cbc6408cc"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Inkbird"
        assert sensor_msg["type"] == "IBS-TH"
        assert sensor_msg["mac"] == "49420800637A"
        assert sensor_msg["packet"] == "no packet id"
        assert sensor_msg["data"]
        assert sensor_msg["temperature probe 1"] == 26.19
        assert sensor_msg["humidity"] == 56.24
        assert sensor_msg["battery"] == 100
        assert sensor_msg["rssi"] == -52

    @pytest.mark.parametrize("man_spec_data, temperature, humidity, battery", [
        ("0aff6704121201ad076408", 11.27, 46.26, 100),
        ("0aff670403120194076408", 11.27, 46.11, 100),
        ("0aff3708240f01bc075408", 21.03, 38.76, 84),
    ])
    def test_inkbird_IBS_TH_external_without_checksum(self, man_spec_data, temperature, humidity, battery):
        """Test Inkbird parser for an IBS-TH with external probe that does not send a valid checksum."""
        data = bytes.fromhex("043e1c020104007a6300084249100409737073" + man_spec_data + "cc")
        sensor_msg, _ = BleParser().parse_raw_data(data)

        assert sensor_msg["type"] == "IBS-TH"
        assert sensor_msg["temperature probe 1"] == temperature
        assert "temperature" not in sensor_msg
        assert sensor_msg["humidity"] == humidity
        assert sensor_msg["battery"] == battery

    def test_inkbird_IBS_TH2_T_only(self):
        """Test Inkbird parser for Inkbird IBS-TH2/P01R."""
        data_string = "043e1c02010400561d000742491004097470730affff0700000031603306c5"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Inkbird"
        assert sensor_msg["type"] == "IBS-TH2/P01B"
        assert sensor_msg["mac"] == "494207001D56"
        assert sensor_msg["packet"] == "no packet id"
        assert sensor_msg["data"]
        assert sensor_msg["temperature"] == 20.47
        assert sensor_msg["battery"] == 51
        assert sensor_msg["rssi"] == -59

    def test_inkbird_IBS_TH2_T_only_2(self):
        """Test Inkbird parser for Inkbird IBS-TH2/P01R."""
        data_string = "043E2302010000242900074249170201060302F0FF04097470730AFF9EF8000000BCBC6406B7"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Inkbird"
        assert sensor_msg["type"] == "IBS-TH2/P01B"
        assert sensor_msg["mac"] == "494207002924"
        assert sensor_msg["packet"] == "no packet id"
        assert sensor_msg["data"]
        assert sensor_msg["temperature"] == -18.9
        assert sensor_msg["battery"] == 100
        assert sensor_msg["rssi"] == -73

    def test_inkbird_IBS_TH2_invalid_checksum(self, caplog):
        """Test Inkbird parser ignores IBS-TH2 data with an invalid checksum."""
        data_string = "043e1c02010400561d000742491004097470730aff0000ffff9b87000008c5"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg is None
        assert "different probe number" not in caplog.text

    @pytest.mark.parametrize("temperature", [
        0.76, 3.05, 11.77, 15.62, 17.49, 17.68, 18.79, 19.72, 20.88, 22.02
    ])
    @pytest.mark.parametrize("name, device_type", [("sps", "IBS-TH"), ("tps", "IBS-TH2/P01B")])
    @pytest.mark.parametrize("service_class", [b"", bytes.fromhex("0302f0ff")])
    def test_inkbird_temperature_equal_to_company_id(self, temperature, name, device_type, service_class):
        """Test Inkbird parser with a temperature that is equal to a company identifier of another brand."""
        mac = bytes.fromhex("492207072083")
        # humidity of 43.54 % starts with 0x02, the same as an iBeacon type
        values = round(temperature * 100).to_bytes(2, "little") + (0x1102).to_bytes(2, "little") + b"\x00"
        man_spec_data = b"\xff" + values + crc16_modbus(values).to_bytes(2, "little") + bytes([33, 8])
        payload = b"\x04\x09" + name.encode() + service_class + bytes([len(man_spec_data)]) + man_spec_data
        report = b"\x02\x01\x00\x00" + mac[::-1] + bytes([len(payload)]) + payload + b"\xb0"
        sensor_msg, _ = BleParser().parse_raw_data(bytes([0x04, 0x3E, len(report)]) + report)

        assert sensor_msg["type"] == device_type
        assert sensor_msg["temperature"] == temperature
        assert sensor_msg["battery"] == 33

    # The values are checked against the tests of https://github.com/Bluetooth-Devices/inkbird-ble
    @pytest.mark.parametrize("payload, temperature, humidity, battery", [
        ("49241223052f0e0110026400000000000000", 27.0, 52.8, 100),  # ITH-13-B
        ("49241223052ff000f9016400000400000000", 24.0, 50.5, 100),  # ITH-13-B
        ("492407110098d80013026401900400000000", 21.6, 53.1, 100),  # ITH-21-B
        ("49240812005efeff48036400640800000000", -0.2, 84.0, 100),  # ITH-11-B
    ])
    def test_inkbird_ith(self, payload, temperature, humidity, battery):
        """Test Inkbird parser for ITH-11-B, ITH-13-B and ITH-21-B."""
        sensor_msg, _ = BleParser().parse_raw_data(self.ith_advertisement(payload))

        assert sensor_msg["firmware"] == "Inkbird"
        assert sensor_msg["type"] == "ITH-11/13/21-B"
        assert sensor_msg["mac"] == payload[:12].upper()
        assert sensor_msg["temperature"] == temperature
        assert sensor_msg["humidity"] == humidity
        assert sensor_msg["battery"] == battery
        assert sensor_msg["rssi"] == -75

    @pytest.mark.parametrize("payload", [
        "49240812005e0000ffff6400640800000000",  # humidity of 6553.5%
        "49240812005e00005d03ff00640800000000",  # battery of 255%
    ])
    def test_inkbird_ith_invalid(self, payload):
        """Test that advertisements with impossible values are ignored."""
        assert BleParser().parse_raw_data(self.ith_advertisement(payload))[0] is None

    @staticmethod
    def ith_advertisement(payload):
        """Return a scan response with the given manufacturer specific data."""
        man_spec_data = bytes.fromhex(payload)
        report = b"\x02\x01\x04\x00" + man_spec_data[5::-1] + b"\x14\x13\xff" + man_spec_data + b"\xb5"
        return b"\x04\x3e" + bytes([len(report)]) + report
