"""The tests for the Xiaomi ble_parser."""
import datetime
import os
import time

import pytest
from ble_monitor.binary_sensor import BaseBinarySensor
from ble_monitor.ble_parser import BleParser
from ble_monitor.ble_parser.xiaomi import (obj4e0c, obj4e0d, obj4e0e, obj4e16,
                                           obj4e17, obj5a16, obj0006, obj0010,
                                           obj560c, obj560d, obj560e, obj1001,
                                           obj1017, obj1019, obj3003, obj4810,
                                           obj4850, obj4851, obj4852, obj5003,
                                           obj5010)
from ble_monitor.const import (BINARY_SENSOR_TYPES, MANUFACTURER_DICT,
                               MEASUREMENT_DICT, SENSOR_TYPES)
from ble_monitor.sensor import StateChangedSensor
from Cryptodome.Cipher import AES
from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import UnitOfTime


class TestXiaomi:
    """Tests for the Xiaomi parser"""

    def test_obj0010_toothbrush_events(self):
        """Only documented start and end events produce toothbrush data."""
        assert obj0010(b"\x00") == {"toothbrush": 1}
        assert obj0010(b"\x00\x03") == {"toothbrush": 1, "counter": 3}
        assert obj0010(b"\x01") == {"toothbrush": 0}
        assert obj0010(b"\x01\x63") == {"toothbrush": 0, "score": 99}
        assert obj0010(b"\x02") == {}
        assert obj0010(b"\x02\x63") == {}
        assert obj0010(b"\xff\x63") == {}

        # Additional bytes remain tolerated for valid events.
        assert obj0010(b"\x00\x03\xaa") == {"toothbrush": 1, "counter": 3}
        assert obj0010(b"\x01\x63\xaa") == {"toothbrush": 0, "score": 99}

    def test_obj5003_battery(self):
        """Test MJWSD07MMC battery parsing."""
        assert obj5003(b"\x64") == {"battery": 100}
        assert obj5003(b"\x3d") == {"battery": 61}
        assert obj5003(b"\x3d\x00") == {"battery": 61}

    def test_obj4e0c_ptx_f1_display_click(self):
        """obj4e0c PTX-F1-Display: unrecognized click is {}; recognized clicks are unchanged."""
        assert obj4e0c(bytes([0]), "PTX-F1-Display") == {}
        assert obj4e0c(bytes([1]), "PTX-F1-Display") == {
            "four btn switch 1": "toggle", "button switch": "single press"
        }
        assert obj4e0c(bytes([4]), "PTX-F1-Display") == {
            "four btn switch 4": "toggle", "button switch": "single press"
        }

    def test_obj4e0d_ptx_f1_display_click(self):
        """obj4e0d PTX-F1-Display: unrecognized click is {}; recognized clicks are unchanged."""
        assert obj4e0d(bytes([0]), "PTX-F1-Display") == {}
        assert obj4e0d(bytes([1]), "PTX-F1-Display") == {
            "four btn switch 1": "toggle", "button switch": "double press"
        }
        assert obj4e0d(bytes([4]), "PTX-F1-Display") == {
            "four btn switch 4": "toggle", "button switch": "double press"
        }

    def test_obj4e0e_ptx_f1_display_click(self):
        """obj4e0e PTX-F1-Display: unrecognized click is {}; recognized clicks are unchanged."""
        assert obj4e0e(bytes([0]), "PTX-F1-Display") == {}
        assert obj4e0e(bytes([1]), "PTX-F1-Display") == {
            "four btn switch 1": "toggle", "button switch": "long press"
        }
        assert obj4e0e(bytes([4]), "PTX-F1-Display") == {
            "four btn switch 4": "toggle", "button switch": "long press"
        }
    def test_obj4e0c_empty_payload(self):
        """obj4e0c: empty payload is {} for every vulnerable device_type; XMWXKG01LM is unaffected."""
        assert obj4e0c(b"", "XMWXKG01YL") == {}
        assert obj4e0c(b"", "K9BB-1BTN") == {}
        assert obj4e0c(b"", "PTX-F1-Display") == {}
        assert obj4e0c(b"", "XMWXKG01LM") == {
            "one btn switch": "toggle",
            "button switch": "single press",
        }

    def test_obj4e0d_empty_payload(self):
        """obj4e0d: empty payload is {} for every vulnerable device_type; XMWXKG01LM is unaffected."""
        assert obj4e0d(b"", "XMWXKG01YL") == {}
        assert obj4e0d(b"", "PTX-F1-Display") == {}
        assert obj4e0d(b"", "XMWXKG01LM") == {
            "one btn switch": "toggle",
            "button switch": "double press",
        }

    def test_obj4e0e_empty_payload(self):
        """obj4e0e: empty payload is {} for every vulnerable device_type; XMWXKG01LM is unaffected."""
        assert obj4e0e(b"", "XMWXKG01YL") == {}
        assert obj4e0e(b"", "PTX-F1-Display") == {}
        assert obj4e0e(b"", "XMWXKG01LM") == {
            "one btn switch": "toggle",
            "button switch": "long press",
        }

    def test_obj4e0c_unrecognized_click(self):
        """obj4e0c: unrecognized click is {} instead of UnboundLocalError; known clicks unchanged."""
        assert obj4e0c(bytes([0]), "XMWXKG01YL") == {}
        assert obj4e0c(bytes([0]), "K9BB-1BTN") == {}
        assert obj4e0c(bytes([1]), "XMWXKG01YL") == {
            "two btn switch left": "toggle", "button switch": "single press"
        }
        assert obj4e0c(bytes([1]), "K9BB-1BTN") == {
            "one btn switch": "toggle", "button switch": "single press"
        }

    def test_obj4e0d_unrecognized_click(self):
        """obj4e0d: unrecognized click is {} instead of UnboundLocalError; known click unchanged."""
        assert obj4e0d(bytes([0]), "XMWXKG01YL") == {}
        assert obj4e0d(bytes([1]), "XMWXKG01YL") == {
            "two btn switch left": "toggle", "button switch": "double press"
        }

    def test_obj4e0e_unrecognized_click(self):
        """obj4e0e: unrecognized click is {} instead of UnboundLocalError; known click unchanged."""
        assert obj4e0e(bytes([0]), "XMWXKG01YL") == {}
        assert obj4e0e(bytes([1]), "XMWXKG01YL") == {
            "two btn switch left": "toggle", "button switch": "long press"
        }

    def test_obj4850_valid_motion_time(self):
        """Test obj4850 parser with a valid 1-byte payload."""
        assert obj4850(bytes.fromhex("05")) == {"motion time": 5}

    def test_obj4850_invalid_motion_time_length(self):
        """Test obj4850 parser with malformed payload lengths."""
        assert obj4850(bytes.fromhex("")) == {}
        assert obj4850(bytes.fromhex("0500")) == {}

    def test_obj4851_valid_duration(self):
        """Test obj4851 parser with a valid 4-byte payload."""
        assert obj4851(bytes.fromhex("05000000")) == {"duration occupancy detected": 5}

    def test_obj4851_invalid_duration_length(self):
        """Test obj4851 parser with malformed payload lengths."""
        assert obj4851(bytes.fromhex("050000")) == {}
        assert obj4851(bytes.fromhex("0500000001")) == {}

    def test_obj4852_valid_duration(self):
        """Test obj4852 parser with a valid 4-byte payload."""
        assert obj4852(bytes.fromhex("0a000000")) == {"duration no occupancy detected": 10}

    def test_obj4852_invalid_duration_length(self):
        """Test obj4852 parser with malformed payload lengths."""
        assert obj4852(bytes.fromhex("0a0000")) == {}
        assert obj4852(bytes.fromhex("0a00000001")) == {}

    def test_obj3003_truncated_payload(self):
        """Test obj3003 parser does not crash on a truncated brushing payload."""
        assert obj3003(bytes.fromhex("00")) == {}
        assert obj3003(bytes.fromhex("0102030405")[:4]) == {}

    def test_obj3003_timestamps_are_utc(self):
        """Test obj3003 timestamps are stable across host timezones."""
        original_tz = os.environ.get("TZ")
        expected_time = datetime.datetime(2023, 6, 29, 10, 50, 43)

        try:
            for timezone_name in ("UTC", "Europe/Brussels"):
                os.environ["TZ"] = timezone_name
                time.tzset()

                assert obj3003(bytes.fromhex("0003629d6453")) == {
                    "toothbrush": 1,
                    "start time": expected_time,
                    "score": 83,
                }
                assert obj3003(bytes.fromhex("0103629d6453")) == {
                    "toothbrush": 0,
                    "end time": expected_time,
                    "score": 83,
                }
        finally:
            if original_tz is None:
                os.environ.pop("TZ", None)
            else:
                os.environ["TZ"] = original_tz
            time.tzset()

    def test_obj0006_low_quality(self):
        """obj0006: match byte 0x03 is reported as low quality."""
        assert obj0006(bytes.fromhex("0100000003"))["result"] == "low quality (too light, fuzzy)"

    def test_obj1001_invalid_input(self):
        """obj1001: invalid length and unrecognized device_type return {} instead of None."""
        assert obj1001(bytes.fromhex("0001"), "YLYK01YL") == {}
        assert obj1001(bytes.fromhex("000102030405"), "YLYK01YL") == {}
        assert obj1001(bytes.fromhex("000000"), "SOME-UNKNOWN-DEVICE") == {}

    def test_obj1001_valid_payload(self):
        """obj1001: a known valid payload still returns the existing result."""
        assert obj1001(bytes.fromhex("000100"), "YLYK01YL") == {
            "remote": "on",
            "button": "single press",
            "remote single press": 1,
        }

    def test_obj4e16_unrecognized_event(self):
        """obj4e16: unrecognized event is {}; recognized event is unchanged."""
        assert obj4e16(bytes.fromhex("02")) == {}
        assert obj4e16(bytes.fromhex("01")) == {"bed occupancy": 1}

    def test_obj4e17_unrecognized_event(self):
        """obj4e17: unrecognized event is {}; recognized event is unchanged."""
        assert obj4e17(bytes.fromhex("02")) == {}
        assert obj4e17(bytes.fromhex("01")) == {"bed occupancy": 0}

    def test_obj4810_unrecognized_sleep_state(self):
        """obj4810: unrecognized sleep_state is {}; recognized values are unchanged."""
        assert obj4810(bytes.fromhex("03")) == {}
        assert obj4810(bytes.fromhex("ff")) == {}
        assert obj4810(bytes.fromhex("01")) == {"sleeping": 1}

    def test_obj5010_unrecognized_sleep_state(self):
        """obj5010: unrecognized sleep_state is {}; recognized values are unchanged."""
        assert obj5010(bytes.fromhex("03")) == {}
        assert obj5010(bytes.fromhex("ff")) == {}
        assert obj5010(bytes.fromhex("01")) == {"sleeping": 1}

    def test_obj5a16_unrecognized_event(self):
        """obj5a16: unrecognized event is {}; recognized event is unchanged."""
        assert obj5a16(bytes.fromhex("04")) == {}
        assert obj5a16(bytes.fromhex("03")) == {"button": "double press"}

    def test_obj560c_obj560d_obj560e_invalid_input(self):
        """obj560c/obj560d/obj560e: unknown click and unsupported device_type return {};
        a recognized click for KS1/KS1BP is unchanged."""
        for fn, press in ((obj560c, "single press"), (obj560d, "double press"), (obj560e, "long press")):
            assert fn(bytes.fromhex("00"), "KS1") == {}
            assert fn(bytes.fromhex("01"), "SOME-UNKNOWN-DEVICE") == {}
            assert fn(bytes.fromhex("01"), "KS1") == {
                "four btn switch 1": "toggle", "button switch": press
            }
            assert fn(bytes.fromhex("01"), "KS1BP") == {
                "four btn switch 1": "toggle", "button switch": press
            }
            assert fn(b"", "KS1") == {}

    @pytest.mark.parametrize("payload, expected", [
        ("0C5600", {"one btn switch": "toggle", "button switch": "single press"}),
        ("0D5600", {"one btn switch": "toggle", "button switch": "double press"}),
        ("0E5600", {"one btn switch": "toggle", "button switch": "long press"}),
        ("0148040000F441", {"temperature": 30.5}),
        ("02480135", {"humidity": 53}),
        ("03500164", {"battery": 100}),
    ])
    @pytest.mark.parametrize("mac_included", [True, False])
    def test_Xiaomi_KS2BB(self, payload, expected, mac_included):
        """Test Xiaomi parser for KS2BB, which sends messages with and without its MAC address."""
        key = bytes(range(16))
        mac = bytes.fromhex("A4C138010203")
        header = bytes.fromhex("58590B5201" if mac_included else "48590B5201")
        counter = bytes.fromhex("9A0000")
        cipher = AES.new(key, AES.MODE_CCM, nonce=mac[::-1] + header[2:] + counter, mac_len=4)
        cipher.update(b"\x11")
        encrypted, token = cipher.encrypt_and_digest(bytes.fromhex(payload))
        service_data = b"\x16\x95\xfe" + header + (mac[::-1] if mac_included else b"") + encrypted + counter + token
        adv = bytes([len(service_data)]) + service_data
        report = b"\x02\x01\x00\x00" + mac[::-1] + bytes([len(adv)]) + adv + b"\xc4"
        sensor_msg, _ = BleParser(aeskeys={mac: key}).parse_raw_data(bytes([0x04, 0x3E, len(report)]) + report)

        assert sensor_msg["type"] == "KS2BB"
        assert sensor_msg["data"]
        assert expected.items() <= sensor_msg.items()
        measurements = MEASUREMENT_DICT["KS2BB"]
        assert set(expected) - {"button switch"} <= {*measurements[0], *measurements[1]}

    def test_Xiaomi_LYWSDCGQ(self):
        """Test Xiaomi parser for LYWSDCGQ."""
        data_string = "043e2502010000219335342d5819020106151695fe5020aa01da219335342d580d1004fe004802c4"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V2)"
        assert sensor_msg["type"] == "LYWSDCGQ"
        assert sensor_msg["mac"] == "582D34359321"
        assert sensor_msg["packet"] == 218
        assert sensor_msg["data"]
        assert sensor_msg["temperature"] == 25.4
        assert sensor_msg["humidity"] == 58.4
        assert sensor_msg["rssi"] == -60

    def test_Xiaomi_CGG1(self):
        """Test Xiaomi parser for CGG1."""
        self.aeskeys = {}
        data_string = "043e2a020100005f12342d585a1e0201061a1695fe5858480b685f12342d585a0b1841e2aa000e00a4964fb5b6"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "814aac74c4f17b6c1581e1ab87816b99"

        p_mac = bytes.fromhex("5A582D34125F")
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        allow_list = self.aeskeys.keys()

        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys, discovery=False, sensor_whitelist=allow_list)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "CGG1-ENCRYPTED"
        assert sensor_msg["mac"] == "5A582D34125F"
        assert sensor_msg["packet"] == 104
        assert sensor_msg["data"]
        assert sensor_msg["humidity"] == 59.6
        assert sensor_msg["rssi"] == -74

    def test_Xiaomi_CGDK2(self):
        """Test Xiaomi parser for CGDK2."""
        self.aeskeys = {}
        data_string = "043e2a02010000892012342d581e0201061a1695fe58586f0607892012342d585f176dd54f0200002fa453faaf"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "a3bfe9853dd85a620debe3620caaa351"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "CGDK2"
        assert sensor_msg["mac"] == "582D34122089"
        assert sensor_msg["packet"] == 7
        assert sensor_msg["data"]
        assert sensor_msg["temperature"] == 22.6
        assert sensor_msg["rssi"] == -81

    def test_Xiaomi_LYWSD02(self):
        """Test Xiaomi parser for LYWSD02."""

    def test_Xiaomi_LYWSD03MMC(self):
        """Test Xiaomi parser for LYWSD03MMC without encryption."""
        data_string = "043e22020100004c94b438c1a416151695fe50305b05034c94b438c1a40d10041001ea01cf"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V3)"
        assert sensor_msg["type"] == "LYWSD03MMC"
        assert sensor_msg["mac"] == "A4C138B4944C"
        assert sensor_msg["packet"] == 3
        assert sensor_msg["data"]
        assert sensor_msg["temperature"] == 27.2
        assert sensor_msg["humidity"] == 49.0
        assert sensor_msg["rssi"] == -49

    def test_Xiaomi_LYWSD02MMC(self):
        """Test Xiaomi parser for LYWSD02MMC."""
        self.aeskeys = {}
        data_string = "043e290201000084535638c1a41d020106191695fe5858e4162c84535638c1a42b6ef2e91200006c884d9eb0"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "a115210eed7a88e50ad52662e732a9fb"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "LYWSD02MMC"
        assert sensor_msg["mac"] == "A4C138565384"
        assert sensor_msg["packet"] == 44
        assert sensor_msg["data"]
        assert sensor_msg["humidity"] == 58
        assert sensor_msg["rssi"] == -80

    def test_Xiaomi_LYWSD03MMC_encrypted(self):
        """Test Xiaomi parser for LYWSD03MMC with encryption."""
        self.aeskeys = {}
        data_string = "043e2a02010000f4830238c1a41e0201061a1695fe58585b0550f4830238c1a495ef58763c26000097e2abb5e2"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "e9ea895fac7cca6d30532432a516f3a8"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "LYWSD03MMC"
        assert sensor_msg["mac"] == "A4C1380283F4"
        assert sensor_msg["packet"] == 80
        assert sensor_msg["data"]
        assert sensor_msg["humidity"] == 46.7
        assert sensor_msg["rssi"] == -30

    def test_Xiaomi_XMWSDJ04MMC(self):
        """Test Xiaomi parser for XMWSDJ04MMC with encryption."""
        self.aeskeys = {}
        data_string = "043e260201000004702565112c1a020106161695fe48590312a41b776e7c96add7000000f2bf545bce"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "b2cf9a553d53571b5657defd582d676e"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "XMWSDJ04MMC"
        assert sensor_msg["mac"] == "2C1165257004"
        assert sensor_msg["packet"] == 164
        assert sensor_msg["data"]
        assert sensor_msg["humidity"] == 45.0
        assert sensor_msg["rssi"] == -50

    def test_Xiaomi_XMMF01JQD(self):
        """Test Xiaomi parser for XMMF01JQD."""
        data_string = "043e240201000154d3e63053e218020106141695fe5030e1048e54d3e63053e2011003010000b8"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V3)"
        assert sensor_msg["type"] == "XMMF01JQD"
        assert sensor_msg["mac"] == "E25330E6D354"
        assert sensor_msg["packet"] == 142
        assert sensor_msg["data"]
        assert sensor_msg["button"] == "left"
        assert sensor_msg["rssi"] == -72

    def test_Xiaomi_CGC1(self):
        """Test Xiaomi parser for CGC1."""

    def test_Xiaomi_CGD1(self):
        """Test Xiaomi parser for CGD1."""

    def test_Xiaomi_CGP1W(self):
        """Test Xiaomi parser for CGP1W."""

    def test_Xiaomi_MHO_C303(self):
        """Test Xiaomi parser for MHO-C303."""

    def test_Xiaomi_MHO_C401(self):
        """Test Xiaomi parser for MHO-C401."""

    def test_Xiaomi_JQJCY01YM1(self):
        """Test Xiaomi parser for JQJCY01YM."""

    def test_Xiaomi_JTYJGD03MI_smoke(self):
        """Test Xiaomi parser for JTYJGD03MI."""
        self.aeskeys = {}
        data_string = "043e2902010000bc9ce344ef541d020106191695fe5859970966bc9ce344ef5401081205000000715ebe90cb"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "5b51a7c91cde6707c9ef18dfda143a58"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "JTYJGD03MI"
        assert sensor_msg["mac"] == "54EF44E39CBC"
        assert sensor_msg["packet"] == 102
        assert sensor_msg["data"]
        assert sensor_msg["smoke"] == 1
        assert sensor_msg["rssi"] == -53

    def test_Xiaomi_JTYJGD03MI_press(self):
        """Test Xiaomi parser for JTYJGD03MI."""
        self.aeskeys = {}
        data_string = "043e2b02010000bc9ce344ef541f0201061b1695fe5859970964bc9ce344ef5422206088fd000000003a148fb3cb"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "5b51a7c91cde6707c9ef18dfda143a58"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "JTYJGD03MI"
        assert sensor_msg["mac"] == "54EF44E39CBC"
        assert sensor_msg["packet"] == 100
        assert sensor_msg["data"]
        assert sensor_msg["button"] == "single press"
        assert sensor_msg["rssi"] == -53

    def test_Xiaomi_HHCCJCY01(self):
        """Test Xiaomi parser for HHCCJCY01."""
        data_string = "043e2802010000f34f6b8d7cc41c020106030295fe141695fe7120980012f34f6b8d7cc40d041002c400a9"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V2)"
        assert sensor_msg["type"] == "HHCCJCY01"
        assert sensor_msg["mac"] == "C47C8D6B4FF3"
        assert sensor_msg["packet"] == 18
        assert sensor_msg["temperature"] == 19.6
        assert sensor_msg["data"]
        assert sensor_msg["rssi"] == -87

    def test_Xiaomi_GCLS002(self):
        """Test Xiaomi parser for GCLS002 / HHCCJCY09."""
        data_string = "043E28020100003E596D8D7CC41C020106030295FE141695FE7120BC03CD3E596D8D7CC40D0410023C01A8"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V2)"
        assert sensor_msg["type"] == "GCLS002"
        assert sensor_msg["mac"] == "C47C8D6D593E"
        assert sensor_msg["packet"] == 205
        assert sensor_msg["temperature"] == 31.6
        assert sensor_msg["data"]
        assert sensor_msg["rssi"] == -88

    def test_Xiaomi_HHCCPOT002(self):
        """Test Xiaomi parser for HHCCPOT002."""

    def test_Xiaomi_WX08ZM(self):
        """Test Xiaomi parser for WX08ZM."""

    def test_Xiaomi_MCCGQ02HL(self):
        """Test Xiaomi parser for MCCGQ02HL."""
        assert obj1019(bytes([0])) == {"opening": 1, "status": "opened"}
        assert obj1019(bytes([1])) == {"opening": 0, "status": "closed"}
        assert obj1019(bytes([2])) == {
            "opening": 1,
            "status": "closing timeout",
        }
        assert obj1019(bytes([3])) == {
            "opening": 1,
            "status": "device reset",
        }
        assert obj1019(bytes([4])) == {}
        assert obj1019(bytes([255])) == {}

    def test_Xiaomi_CGH1(self):
        """Test Xiaomi parser for CGH1."""

    def test_Xiaomi_YM_K1501(self):
        """Test Xiaomi parser for YM-K1501."""

    def test_Xiaomi_V_SK152(self):
        """Test Xiaomi parser for V-SK152."""

    def test_Xiaomi_SJWS01LM(self):
        """Test Xiaomi parser for SJWS01LM."""
        self.aeskeys = {}
        data_string = "043e2902010000bc27e044ef541d020106191695fe5859630808bc27e044ef54f58fe704000000fc69d15ca8"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "255e6cabb39b2eddd0de992b9fee2bf2"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "SJWS01LM"
        assert sensor_msg["mac"] == "54EF44E027BC"
        assert sensor_msg["packet"] == 8
        assert sensor_msg["data"]
        assert sensor_msg["moisture detected"]
        assert sensor_msg["rssi"] == -88

    def test_Xiaomi_RS1BB(self):
        """Test Xiaomi parser for LINP-RS1BB."""
        self.aeskeys = {}
        data_string = "043E2902010000674cb938c1a41d020106191695fe58590F3F4A674CB938C1A4D6E57B83040000D01E0B4BC0"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "33ede53321bc73c790a8daae4581f3d5"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "RS1BB"
        assert sensor_msg["mac"] == "A4C138B94C67"
        assert sensor_msg["packet"] == 74
        assert sensor_msg["data"]
        assert sensor_msg["moisture detected"] == 0
        assert sensor_msg["rssi"] == -64

    def test_Xiaomi_PS1BB(self):
        """Test Xiaomi parser for Linptech PS1BB."""
        self.aeskeys = {}
        data_string = "043E26020100009bd60f38c1a41a020106161695fe48594c3f21f4957fb405c9cf040000d8252537CC"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "9b4441bc2505db3c3484bae6b7631b34"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "PS1BB"
        assert sensor_msg["mac"] == "A4C1380FD69B"
        assert sensor_msg["packet"] == 33
        assert sensor_msg["data"]
        assert sensor_msg["pressure present duration"] == 7800
        assert sensor_msg["rssi"] == -52

    def test_Xiaomi_MJYD02YL(self):
        """Test Xiaomi parser for MJYD02YL."""
        assert obj1017(bytes.fromhex("00000000")) == {
            "motion": 1,
            "no motion time": 0,
        }
        assert obj1017(bytes.fromhex("78000000")) == {
            "motion": 0,
            "no motion time": 120,
        }

        assert "no motion time" in MEASUREMENT_DICT["MJYD02YL"][1]
        assert MEASUREMENT_DICT["MJYD02YL"][2] == ["light", "motion"]

        sensor_description = next(
            sensor for sensor in SENSOR_TYPES if sensor.key == "no motion time"
        )
        assert sensor_description.native_unit_of_measurement == UnitOfTime.SECONDS
        assert sensor_description.device_class == SensorDeviceClass.DURATION
        assert sensor_description.state_class == SensorStateClass.MEASUREMENT

    def test_Xiaomi_MJWSD05MMC_new_device_id(self):
        """Test Xiaomi parser for MJWSD05MMC with device id 0x4C47."""
        data = bytes.fromhex("043E1F02010000611F6038C1A413121695FE5050474C7C611F6038C1A4024C012DC4")
        sensor_msg, _ = BleParser().parse_raw_data(data)

        assert sensor_msg["type"] == "MJWSD05MMC"
        assert sensor_msg["mac"] == "A4C138601F61"
        assert sensor_msg["humidity"] == 45

    def test_Xiaomi_MJWSD06MMC(self):
        """Test Xiaomi parser for MJWSD06MMC with encryption."""
        self.aeskeys = {}
        data_string = "043E290201000107158038C1A41D020106191695FE5859B5553407158038C1A4BCC732980E000066960F10C6"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "4d8f1373fb4d3bab557d0ebd1c78f8c4"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "MJWSD06MMC"
        assert sensor_msg["mac"] == "A4C138801507"
        assert sensor_msg["packet"] == 52
        assert sensor_msg["data"]
        assert sensor_msg["humidity"] == 39
        assert sensor_msg["rssi"] == -58

    def test_Xiaomi_MJWSD06MMC_alternate_id(self):
        """Recognize the 0x5BEA advertisements reported in issue #1559."""
        parser = BleParser()
        mac = bytes.fromhex("A4C13846A433")
        encrypted = bytes.fromhex("191695fe5859ea5bd733a44638c1a445691b6c060000b054c2d3")
        presence_only = bytes.fromhex("0e1695fe1059ea5bde33a44638c1a4")

        sensor, _ = parser.parse_advertisement(mac, -58, service_data_list=[encrypted])

        assert sensor["type"] == "MJWSD06MMC"
        assert sensor["mac"] == "A4C13846A433"
        assert sensor["packet"] == 0xD7
        assert sensor["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor["data"] is False

        sensor, _ = parser.parse_advertisement(mac, -58, service_data_list=[presence_only])

        assert sensor is None
        assert parser.lpacket_ids[mac] == 0xDE

    def test_Xiaomi_MJWSD07MMC(self):
        """Test Xiaomi parser for MJWSD07MMC with encryption."""
        self.aeskeys = {}
        aeskey = "d779248e0d41c08dc2eeed4e22e95881"
        p_mac = bytes.fromhex("A4C138094463")
        p_key = bytes.fromhex(aeskey)
        self.aeskeys[p_mac] = p_key

        test_cases = [
            (
                "043E290201000163440938C1A41D020106191695FE5859B99ACF63440938C1A4"
                "96A9C0A8020000ECB05864C6",
                207,
                {"humidity": 61},
            ),
            (
                "043E260201000163440938C1A41A020106161695FE4859B99ADD9DEBB0E417E2"
                "B5020000C2C4B47EC6",
                221,
                {"temperature": 26.2},
            ),
            (
                "043E2A0201000163440938C1A41E0201061A1695FE5859B99ADC63440938C1A4"
                "4F51577A52020000F1FF18DEC6",
                220,
                {"co2": 532},
            ),
            (
                "043E290201000163440938C1A41D020106191695FE5859B99A0163440938C1A4"
                "3A721004040000DAACEDC3C6",
                1,
                {"battery": 100},
            ),
        ]

        for data_string, packet, expected in test_cases:
            data = bytes(bytearray.fromhex(data_string))
            # pylint: disable=unused-variable
            ble_parser = BleParser(aeskeys=self.aeskeys)
            sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

            assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
            assert sensor_msg["type"] == "MJWSD07MMC"
            assert sensor_msg["mac"] == "A4C138094463"
            assert sensor_msg["packet"] == packet
            assert sensor_msg["data"]
            assert sensor_msg["rssi"] == -58
            for key, value in expected.items():
                if isinstance(value, float):
                    assert sensor_msg[key] == pytest.approx(value)
                else:
                    assert sensor_msg[key] == value
        assert MANUFACTURER_DICT["MJWSD07MMC"] == "Xiaomi"
        assert MEASUREMENT_DICT["MJWSD07MMC"][0] == [
            "temperature", "humidity", "co2", "battery", "rssi"
        ]

    def test_Xiaomi_MUE4094RT(self):
        """Test Xiaomi parser for MUE4094RT."""
        data_string = "043e1c020102010c39b2e870de100201060c1695fe4030dd032403000101c6"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V3)"
        assert sensor_msg["type"] == "MUE4094RT"
        assert sensor_msg["mac"] == "DE70E8B2390C"
        assert sensor_msg["packet"] == 36
        assert sensor_msg["data"]
        assert sensor_msg["motion"] == 1
        assert sensor_msg["motion timer"] == 1
        assert sensor_msg["rssi"] == -58

    def test_Xiaomi_RTCGQ02LM(self):
        """Test Xiaomi parser for RTCGQ02LM with wrong encryption key."""
        self.aeskeys = {}
        data_string = "043e2b020103000fc4e044ef541f0201061b1695fe58598d0a170fc4e044ef547cc27a5c03a1000000790df258bb"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "FFD8CE9C08AE7533A79BDAF0BB755E96"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "RTCGQ02LM"
        assert sensor_msg["mac"] == "54EF44E0C40F"
        assert sensor_msg["packet"] == 23
        assert sensor_msg["data"] is False
        assert sensor_msg["rssi"] == -69

    def test_Xiaomi_CGPR1(self):
        """Test Xiaomi parser for CGPR1."""

    def test_Xiaomi_MMC_T201_1(self):
        """Test Xiaomi parser for MMC-T201-1."""
        data_string = "043e2b02010000c16fddf981001f02010603020918171695fe7022db006fc16fddf9810009002005c60d630d51b1"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V2)"
        assert sensor_msg["type"] == "MMC-T201-1"
        assert sensor_msg["mac"] == "0081F9DD6FC1"
        assert sensor_msg["packet"] == 111
        assert sensor_msg["data"]
        assert sensor_msg["temperature"] == 36.87199806168224
        assert sensor_msg["battery"] == 81
        assert sensor_msg["rssi"] == -79

    def test_Xiaomi_MMC_W505(self):
        """Test Xiaomi parser for MMC-W505."""
        data_string = "043e4a02010201dbab531824d03e02010603020918151695fe702291030fdbab531824d0090a0002750d0709094d4d432d573530350000000000000000000000000000000000000000000000c6"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V2)"
        assert sensor_msg["type"] == "MMC-W505"
        assert sensor_msg["mac"] == "D0241853ABDB"
        assert sensor_msg["packet"] == 15
        assert sensor_msg["data"]
        assert sensor_msg["temperature"] == 34.45
        assert sensor_msg["rssi"] == -58

    def test_Xiaomi_M1S_T500(self):
        """Test Xiaomi parser for M1S-T500."""
        data_string = "043e2402010001115b174371e618020106141695fe7130890437115b174371e6091000020003dc"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V3)"
        assert sensor_msg["type"] == "M1S-T500"
        assert sensor_msg["mac"] == "E67143175B11"
        assert sensor_msg["packet"] == 55
        assert sensor_msg["data"]
        assert sensor_msg["toothbrush"] == 1
        assert sensor_msg["counter"] == 3
        assert sensor_msg["rssi"] == -36

        # A subsequent real start advertisement from issue #319 increments the counter.
        data_string = "043e2402010001115b174371e618020106141695fe7130890439115b174371e6091000020004cd"
        data = bytes(bytearray.fromhex(data_string))
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["packet"] == 57
        assert sensor_msg["toothbrush"] == 1
        assert sensor_msg["counter"] == 4
        assert sensor_msg["rssi"] == -51

    def test_Xiaomi_M1S_T500_counter_entity(self):
        """Test M1S-T500 standalone counter and legacy toothbrush attribute."""
        assert "counter" in MEASUREMENT_DICT["M1S-T500"][1]

        counter_description = next(
            item for item in SENSOR_TYPES if item.key == "counter"
        )
        assert counter_description.sensor_class == "StateChangedSensor"
        assert counter_description.native_unit_of_measurement is None

        counter_sensor = StateChangedSensor.__new__(StateChangedSensor)
        counter_sensor.entity_description = counter_description
        counter_sensor._extra_state_attributes = {}
        counter_sensor._state = None
        counter_sensor._type = "mac"
        counter_sensor.pending_update = False

        toothbrush = BaseBinarySensor.__new__(BaseBinarySensor)
        toothbrush.entity_description = next(
            item for item in BINARY_SENSOR_TYPES if item.key == "toothbrush"
        )
        toothbrush._device_type = "M1S-T500"
        toothbrush._extra_state_attributes = {}
        toothbrush._newstate = None
        toothbrush._type = "mac"

        for packet, counter in ((55, 3), (57, 4)):
            sensor_msg = {
                "toothbrush": 1,
                "counter": counter,
                "packet": packet,
                "rssi": -36,
                "firmware": "Xiaomi (MiBeacon V3)",
                "mac": "E67143175B11",
                "type": "M1S-T500",
            }
            counter_sensor.collect(sensor_msg, period_cnt=0)
            toothbrush.collect(sensor_msg)
            assert counter_sensor._state == counter
            assert counter_sensor.pending_update is True
            assert toothbrush._extra_state_attributes["counter"] == counter

    def test_Xiaomi_M1S_T500_consumable(self):
        """Test a synthetic M1S-T500 consumable advertisement."""
        # Synthetic MiBeacon V3 object 0x1013, length 1, value 90.
        data_string = "043e2302010001115b174371e617020106131695fe713089043a115b174371e6091310015adc"
        data = bytes(bytearray.fromhex(data_string))

        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert "consumable" in MEASUREMENT_DICT["M1S-T500"][0]
        assert any(sensor.key == "consumable" for sensor in SENSOR_TYPES)
        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V3)"
        assert sensor_msg["type"] == "M1S-T500"
        assert sensor_msg["mac"] == "E67143175B11"
        assert sensor_msg["packet"] == 58
        assert sensor_msg["data"]
        assert sensor_msg["consumable"] == 90
        assert sensor_msg["rssi"] == -36
        assert tracker_msg is None

    def test_Xiaomi_T700(self):
        """Test Xiaomi parser for T700."""
        self.aeskeys = {}
        data_string = "043e28020102010c483f34deed1c020106181695fe48580608c9480ef11281079733fc1400005644db41c6"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "1330b99cded13258acc391627e9771f7"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "T700"
        assert sensor_msg["mac"] == "EDDE343F480C"
        assert sensor_msg["packet"] == 201
        assert sensor_msg["data"]
        assert sensor_msg["toothbrush"] == 0
        assert sensor_msg["score"] == 83
        assert sensor_msg["end time"] == datetime.datetime(2023, 6, 29, 10, 50, 43)
        assert sensor_msg["rssi"] == -58

    def test_Xiaomi_T700_duration(self):
        """Test the brushing duration, calculated from the start and end messages."""
        mac = bytes.fromhex("EDDE343F480C")
        start, end = (
            bytes.fromhex("043e" + length + "020102010c483f34deed" + payload + "c6")
            for length, payload in (
                ("27", "1b020106171695fe48580608c78c484817b88ac9e914000026105d03"),
                ("28", "1c020106181695fe48580608c9480ef11281079733fc1400005644db41"),
            )
        )
        ble_parser = BleParser(aeskeys={mac: bytes.fromhex("1330b99cded13258acc391627e9771f7")})

        # The start of brushing was not received
        assert "duration" not in ble_parser.parse_raw_data(end)[0]

        sensor_msg, _ = ble_parser.parse_raw_data(start)
        assert sensor_msg["toothbrush"] == 1
        assert "duration" not in sensor_msg
        sensor_msg, _ = ble_parser.parse_raw_data(end)
        assert sensor_msg["toothbrush"] == 0
        assert sensor_msg["duration"] == 121
        assert "duration" in MEASUREMENT_DICT["T700"][1]

        # The start that was received belongs to an older session
        ble_parser.brushing_start[mac] = datetime.datetime(2023, 6, 28, 10, 50, 43)
        assert "duration" not in ble_parser.parse_raw_data(end)[0]

    def test_Xiaomi_ZNMS16LM_fingerprint(self):
        """Test Xiaomi parser for ZNMS16LM."""
        data_string = "043e2a02010000918aeb441fd71e020106030295fe161695fe50449e0642918aeb441fd7060005ffffffff00a9"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V4)"
        assert sensor_msg["type"] == "ZNMS16LM"
        assert sensor_msg["mac"] == "D71F44EB8A91"
        assert sensor_msg["packet"] == 66
        assert sensor_msg["data"]
        assert sensor_msg["fingerprint"] == 1
        assert sensor_msg["result"] == "match successful"
        assert sensor_msg["key id"] == "unknown operator"
        assert sensor_msg["rssi"] == -87

    def test_Xiaomi_ZNMS16LM_lock(self):
        """Test Xiaomi parser for ZNMS16LM."""
        data_string = "043e2e02010000918aeb441fd722020106030295fe1a1695fe50449e0643918aeb441fd70b000920020001807c442f61a9"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V4)"
        assert sensor_msg["type"] == "ZNMS16LM"
        assert sensor_msg["mac"] == "D71F44EB8A91"
        assert sensor_msg["packet"] == 67
        assert sensor_msg["data"]
        assert sensor_msg["lock"] == 1
        assert sensor_msg["action"] == "unlock outside the door"
        assert sensor_msg["method"] == "biometrics"
        assert sensor_msg["error"] is None
        assert sensor_msg["key id"] == 2
        assert sensor_msg["rssi"] == -87

    def test_Xiaomi_SV40_door(self):
        """Test Xiaomi parser for Lockin SV40."""
        self.aeskeys = {}
        data_string = "043E27020100003d04a3330c981B020106171695fe4855c211144e28703276fccd3d00000080e72280C0"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "54d84797cb77f9538b224b305c877d1e"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "SV40"
        assert sensor_msg["mac"] == "980C33A3043D"
        assert sensor_msg["packet"] == 20
        assert sensor_msg["data"]
        assert sensor_msg["door"] == 0
        assert sensor_msg["door action"] == "close the door"
        assert sensor_msg["rssi"] == -64

    def test_Xiaomi_SV40_lock(self):
        """Test Xiaomi parser for Lockin SV40."""
        self.aeskeys = {}
        data_string = "043E2B020100003d04a3330c981F0201061b1695fe4855c211165068b6fe3c878095c8a5834f000000463221c6C0"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "54d84797cb77f9538b224b305c877d1e"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "SV40"
        assert sensor_msg["mac"] == "980C33A3043D"
        assert sensor_msg["packet"] == 22
        assert sensor_msg["data"]
        assert sensor_msg["lock"] == 1
        assert sensor_msg["locktype"] == "lock"
        assert sensor_msg["action"] == "unlock inside the door"
        assert sensor_msg["method"] == "automatic"
        assert sensor_msg["error"] is None
        assert sensor_msg["key id"] == 0
        assert sensor_msg["rssi"] == -64

    def test_Xiaomi_YLAI003(self):
        """Test Xiaomi parser for YLAI003."""

    def test_Xiaomi_YLYK01YL(self):
        """Test Xiaomi parser for YLYK01YL."""
        data_string = "043E21020103007450E94124F815141695FE503053013F7450E94124F8011003000000E0"
        data = bytes(bytearray.fromhex(data_string))

        # pylint: disable=unused-variable
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V3)"
        assert sensor_msg["type"] == "YLYK01YL"
        assert sensor_msg["mac"] == "F82441E95074"
        assert sensor_msg["packet"] == 63
        assert sensor_msg["data"]
        assert sensor_msg["remote"] == "on"
        assert sensor_msg["button"] == "single press"
        assert sensor_msg["remote single press"] == 1
        assert sensor_msg["rssi"] == -32

    def test_Xiaomi_YLYK01YL_FANCL(self):
        """Test Xiaomi parser for YLYK01YL-FANCL."""

    def test_Xiaomi_YLYK01YL_VENFAN(self):
        """Test Xiaomi parser for YLYK01YL-VENFAN."""

    def test_Xiaomi_YLYB01YL_BHFRC(self):
        """Test Xiaomi parser for YLYB01YL-BHFRC."""

    def test_Xiaomi_YLKG07YL_press(self):
        """Test Xiaomi parser for YLKG07YL, YLKG08YL while pressing dimmer (no rotation)."""
        self.aeskeys = {}
        data_string = "043E25020103008B98C54124F819181695FE5830B603D28B98C54124F8C3491476757E00000099DE"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "b853075158487ca39a5b5ea9"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V3 encrypted)"
        assert sensor_msg["type"] == "YLKG07YL/YLKG08YL"
        assert sensor_msg["mac"] == "F82441C5988B"
        assert sensor_msg["packet"] == 210
        assert sensor_msg["data"]
        assert sensor_msg["steps"] == 1
        assert sensor_msg["dimmer"] == "short press"
        assert sensor_msg["rssi"] == -34

    def test_Xiaomi_YLKG07YL_rotate(self):
        """Test Xiaomi parser for YLKG07YL, YLKG08YL while rotating dimmer."""
        self.aeskeys = {}
        data_string = "043e25020103008b98c54124f819181695fe5830b603368b98c54124f88bb8f2661351000000d6ef"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "b853075158487ca39a5b5ea9"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V3 encrypted)"
        assert sensor_msg["type"] == "YLKG07YL/YLKG08YL"
        assert sensor_msg["mac"] == "F82441C5988B"
        assert sensor_msg["packet"] == 54
        assert sensor_msg["data"]
        assert sensor_msg["steps"] == 1
        assert sensor_msg["dimmer"] == "rotate left"
        assert sensor_msg["rssi"] == -17

    def test_Xiaomi_K9B(self):
        """Test Xiaomi parser for K9B."""

    def test_Xiaomi_XMWXKG01YL(self):
        """Test Xiaomi parser for XMWXKG01YL."""

    def test_Xiaomi_DSL_C08(self):
        """Test Xiaomi parser for DSL-C08."""

    def test_Linptech_M1SBB_4A12(self):
        """Test Xiaomi parser for Linptech MS1BB(MI) with 0x4a12 data packet."""
        self.aeskeys = {}
        data_string = "043E290201030067e56638c1a41d020106191695fe585989189a67e56638c1a49dd97af3260000c8a60bd5DE"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "0fdcc30fe9289254876b5ef7c11ef1f0"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "MS1BB(MI)"
        assert sensor_msg["mac"] == "A4C13866E567"
        assert sensor_msg["packet"] == 154
        assert sensor_msg["data"]
        assert sensor_msg["opening"] == 1
        assert sensor_msg["rssi"] == -34

    def test_Linptech_M1SBB(self):
        """Test Xiaomi parser for Linptech MS1BB(MI) with 0x4804 data packet."""
        self.aeskeys = {}
        data_string = "043E290201030067e56638c1a41d020106191695fe585989187667e56638c1a4aa8902ba26000023c3bca8DE"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "0fdcc30fe9289254876b5ef7c11ef1f0"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "MS1BB(MI)"
        assert sensor_msg["mac"] == "A4C13866E567"
        assert sensor_msg["packet"] == 118
        assert sensor_msg["data"]
        assert sensor_msg["opening"] == 1
        assert sensor_msg["rssi"] == -34

    def test_Xiaomi_XMZNMS08LM_lock(self):
        """Test Xiaomi parser for XMZNMS08LM lock."""
        self.aeskeys = {}
        data_string = "043E2B0201000198BE447389EE1F0201061B1695FE4855390E35BF9FD9A08BEFF236EC5BD8315300008E550B6EBE"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "2c3795afa33019a8afdc17ba99e6f217"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "XMZNMS08LM"
        assert sensor_msg["mac"] == "EE897344BE98"
        assert sensor_msg["packet"] == 53
        assert sensor_msg["data"]
        assert sensor_msg["lock"] == 1
        assert sensor_msg["locktype"] == "lock"
        assert sensor_msg["action"] == "unlock outside the door"
        assert sensor_msg["method"] == "biometrics"
        assert sensor_msg["error"] is None
        assert sensor_msg["key id"] == 2
        assert sensor_msg["rssi"] == -66

    def test_Xiaomi_XMZNMS08LM_door(self):
        """Test Xiaomi parser for XMZNMS08LM door."""
        self.aeskeys = {}
        data_string = "043E270201000198BE447389EE1B020106171695FE4855390E339C71C0241FFFEE8053000002B4C539C0"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "2c3795afa33019a8afdc17ba99e6f217"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "XMZNMS08LM"
        assert sensor_msg["mac"] == "EE897344BE98"
        assert sensor_msg["packet"] == 51
        assert sensor_msg["data"]
        assert sensor_msg["door"] == 0
        assert sensor_msg["door action"] == "close the door"
        assert sensor_msg["rssi"] == -64

    def test_linptech_HS1BB_battery(self):
        """Test Xiaomi parser for linptech HS1BB battery."""
        self.aeskeys = {}
        data_string = "043E2902010001e98e0538c1a41D020106191695fe5859eb2a9ee98e0538c1a4d07ad3e338000033635d10C6"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "7475a4a77584401780ffc3ee62dd353c"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "HS1BB(MI)"
        assert sensor_msg["mac"] == "A4C138058EE9"
        assert sensor_msg["packet"] == 158
        assert sensor_msg["data"]
        assert sensor_msg["battery"] == 100
        assert sensor_msg["rssi"] == -58

    def test_linptech_HS1BB_no_motion(self):
        """Test Xiaomi parser for linptech HS1BB no motion (not used in HA)."""
        self.aeskeys = {}
        data_string = "043E2A02010001e98e0538c1a41E0201061a1695fe5859eb2ac1e98e0538c1a40759530f8d380000b77a70f8C6"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "7475a4a77584401780ffc3ee62dd353c"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "HS1BB(MI)"
        assert sensor_msg["mac"] == "A4C138058EE9"
        assert sensor_msg["packet"] == 193
        assert sensor_msg["data"]
        assert sensor_msg["motion"] == 0
        assert sensor_msg["no motion time"] == 60
        assert sensor_msg["rssi"] == -58

    def test_linptech_HS1BB_illuminance_motion(self):
        """Test Xiaomi parser for linptech HS1BB illuminance and motion."""
        self.aeskeys = {}
        data_string = "043E2602010001e98e0538c1a41A020106161695fe4859eb2ac2fce02ca0b43af2380000a2d9f05fC6"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "7475a4a77584401780ffc3ee62dd353c"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "HS1BB(MI)"
        assert sensor_msg["mac"] == "A4C138058EE9"
        assert sensor_msg["packet"] == 194
        assert sensor_msg["data"]
        assert sensor_msg["motion"] == 1
        assert sensor_msg["motion timer"] == 1
        assert sensor_msg["illuminance"] == 228.0
        assert sensor_msg["rssi"] == -58

    def test_linptech_ES3_illuminance(self):
        """Test Xiaomi parser for linptech ES3."""
        self.aeskeys = {}
        data_string = "043E260201000176c3c738c1a41a020106161695fe4859fb50d986d27e8f5313e900000030ad6da8C6"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "b26295a7a08fbac306c8706ade7f0fe4"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "ES3"
        assert sensor_msg["mac"] == "A4C138C7C376"
        assert sensor_msg["packet"] == 217
        assert sensor_msg["data"]
        assert sensor_msg["illuminance"] == 173.0
        assert sensor_msg["rssi"] == -58

    def test_linptech_ES3_occupancy(self):
        """Test Xiaomi parser for linptech ES3."""
        self.aeskeys = {}
        data_string = "043E290201000176c3c738c1a41D020106191695fe5859fb50da76c3c738c1a4aabc4c16000000c60c1646C6"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "b26295a7a08fbac306c8706ade7f0fe4"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "ES3"
        assert sensor_msg["mac"] == "A4C138C7C376"
        assert sensor_msg["packet"] == 218
        assert sensor_msg["data"]
        assert sensor_msg["occupancy"] == 1
        assert sensor_msg["rssi"] == -58

    def test_linptech_ES3_data_only_motion_clear(self):
        """Test Xiaomi parser for linptech ES3 data-only frame."""
        self.aeskeys = {}
        # This is a real data-only frame for ES3 with MAC A4:C1:38:A4:88:8A
        data_string = "043e29020100018a88a438c1a41d020106191695fe5859fb50328a88a438c1a4458a85b796000048fe13bac6"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "fb352ea2139ab095877a9e2ae600c912"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "ES3"
        assert sensor_msg["mac"] == "A4C138A4888A"
        assert sensor_msg["packet"] == 50
        assert sensor_msg["data"]
        assert sensor_msg["occupancy"] == 0  # Should be implicitly set to 0 for data-only frames
        assert sensor_msg["rssi"] == -58

    def test_MJZNZ018H_bed_occupancy(self):
        """Test Xiaomi parser for MJZNZ018H bed occupancy sensor."""
        self.aeskeys = {}
        data_string = "043E29020100007b37d6d1b5cc1D020106191695fe5859db20177b37d6d1b5cc86f2d4ce0200002b6ba459CC"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "13f072b8c8469f54ac2c333ee746d771"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "MJZNZ018H"
        assert sensor_msg["mac"] == "CCB5D1D6377B"
        assert sensor_msg["packet"] == 23
        assert sensor_msg["data"]
        assert sensor_msg["bed occupancy"] == 0
        assert sensor_msg["rssi"] == -52

    def test_MJZNZ018H_double_click(self):
        """Test Xiaomi parser for MJZNZ018H double click in button."""
        self.aeskeys = {}
        data_string = "043E29020100007b37d6d1b5cc1D020106191695fe5859db20b57b37d6d1b5cceeac2cf2030000af66e6b0CC"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "13f072b8c8469f54ac2c333ee746d771"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "MJZNZ018H"
        assert sensor_msg["mac"] == "CCB5D1D6377B"
        assert sensor_msg["packet"] == 181
        assert sensor_msg["data"]
        assert sensor_msg["button"] == "double press"
        assert sensor_msg["rssi"] == -52

    def test_MJZNZ018H_battery(self):
        """Test Xiaomi parser for MJZNZ018H battery sensor."""
        self.aeskeys = {}
        data_string = "043E29020100007b37d6d1b5cc1D020106191695fe5859db200a7b37d6d1b5cce79fcf95020000a0e4f773CC"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "13f072b8c8469f54ac2c333ee746d771"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "MJZNZ018H"
        assert sensor_msg["mac"] == "CCB5D1D6377B"
        assert sensor_msg["packet"] == 10
        assert sensor_msg["data"]
        assert sensor_msg["battery"] == 76
        assert sensor_msg["rssi"] == -52

    def test_XMWXKG01LM_single_click(self):
        """Test Xiaomi parser for XMWXKG01LM single click on switch."""
        self.aeskeys = {}
        data_string = "043E28020100000d692a3cc2181C020106181695fe58598723ff0d692a3cc21876d7a70800006024e757C0"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "c533a5ab361b0a24de4d21d1d9a3d8a1"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "XMWXKG01LM"
        assert sensor_msg["mac"] == "18C23C2A690D"
        assert sensor_msg["packet"] == 255
        assert sensor_msg["data"]
        assert sensor_msg["one btn switch"] == "toggle"
        assert sensor_msg["button switch"] == "single press"
        assert sensor_msg["rssi"] == -64

    def test_XMWXKG01LM_double_click(self):
        """Test Xiaomi parser for XMWXKG01LM double click on switch."""
        self.aeskeys = {}
        data_string = "043E28020100000d692a3cc2181C020106181695fe58598723010d692a3cc218f397dd09000079826b9dC0"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "c533a5ab361b0a24de4d21d1d9a3d8a1"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "XMWXKG01LM"
        assert sensor_msg["mac"] == "18C23C2A690D"
        assert sensor_msg["packet"] == 1
        assert sensor_msg["data"]
        assert sensor_msg["one btn switch"] == "toggle"
        assert sensor_msg["button switch"] == "double press"
        assert sensor_msg["rssi"] == -64

    def test_XMWXKG01LM_long_click(self):
        """Test Xiaomi parser for XMWXKG01LM long click on switch."""
        self.aeskeys = {}
        data_string = "043E28020100000d692a3cc2181C020106181695fe58598723030d692a3cc218258824090000a360b8a1C0"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "c533a5ab361b0a24de4d21d1d9a3d8a1"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "XMWXKG01LM"
        assert sensor_msg["mac"] == "18C23C2A690D"
        assert sensor_msg["packet"] == 3
        assert sensor_msg["data"]
        assert sensor_msg["one btn switch"] == "toggle"
        assert sensor_msg["button switch"] == "long press"
        assert sensor_msg["rssi"] == -64

    def test_Xiaomi_PTX(self):
        """Test Xiaomi parser for PTX BLE wireless switch."""
        self.aeskeys = {}
        data_string = "043E2802010000adb9a538c1a41c020106181695fe5859bb3804adb9a538c1a4dc10b50400002c122fb6CC"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "a74510b40386d35ae6227a7451efc76e"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "PTX"
        assert sensor_msg["mac"] == "A4C138A5B9AD"
        assert sensor_msg["packet"] == 4
        assert sensor_msg["data"]
        assert sensor_msg["one btn switch"] == "toggle"
        assert sensor_msg["button switch"] == "single press"
        assert sensor_msg["rssi"] == -52

    def test_Xiaomi_PTX_F1_Display_single_press(self):
        """Test Xiaomi parser for PTX-F1-Display single press on switch 4."""
        self.aeskeys = {}
        data_string = "043E3E0201000066554433221132020106191695FE5859C5642D6655443322112D9475BB270100AB9CBFA914093039303631352E72656D6F74652E7831737764C6".replace(" ", "")
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "00112233445566778899aabbccddeeff"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "PTX-F1-Display"
        assert sensor_msg["mac"] == "112233445566"
        assert sensor_msg["packet"] == 45
        assert sensor_msg["data"]
        assert sensor_msg["four btn switch 4"] == "toggle"
        assert sensor_msg["button switch"] == "single press"
        assert sensor_msg["rssi"] == -58
        assert sensor_msg["local_name"] == "090615.remote.x1swd"

    def test_Xiaomi_PTX_F1_Display_temperature(self):
        """Test Xiaomi parser for PTX-F1-Display temperature."""
        self.aeskeys = {}
        data_string = (
            "043E29020100006655443322111D020106191695FE5859C56433665544332211997B546B0C01009089C35AC4"
        ).replace(" ", "")
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "00112233445566778899aabbccddeeff"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "PTX-F1-Display"
        assert sensor_msg["mac"] == "112233445566"
        assert sensor_msg["packet"] == 51
        assert sensor_msg["data"]
        assert sensor_msg["temperature"] == 25
        assert sensor_msg["rssi"] == -60
        assert sensor_msg["local_name"] == ""

    def test_Xiaomi_PTX_F1_Display_humidity(self):
        """Test Xiaomi parser for PTX-F1-Display humidity."""
        self.aeskeys = {}
        data_string = "043E29020100006655443322111D020106191695FE5859C56433665544332211D67B54550C01001D8F98BBC4".replace(" ", "")
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "00112233445566778899aabbccddeeff"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "PTX-F1-Display"
        assert sensor_msg["mac"] == "112233445566"
        assert sensor_msg["packet"] == 51
        assert sensor_msg["data"]
        assert sensor_msg["humidity"] == 39
        assert sensor_msg["rssi"] == -60
        assert sensor_msg["local_name"] == ""

    def test_Xiaomi_XMPIRO2SXS(self):
        """Test Xiaomi parser for XMPIRO2SXS."""
        self.aeskeys = {}
        data_string = "043E260201000043ea2d958edc1a020106161695fe485931350b64799117331ef4020000c5d2f6acCC"
        data = bytes(bytearray.fromhex(data_string))

        aeskey = "685d647dc5e7bc9bcfcf5a1357bd2114"

        is_ext_packet = True if data[3] == 0x0D else False
        mac = (data[8 if is_ext_packet else 7:14 if is_ext_packet else 13])[::-1]
        mac_address = mac.hex()
        p_mac = bytes.fromhex(mac_address.replace(":", "").lower())
        p_key = bytes.fromhex(aeskey.lower())
        self.aeskeys[p_mac] = p_key
        # pylint: disable=unused-variable
        ble_parser = BleParser(aeskeys=self.aeskeys)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(data)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "XMPIRO2SXS"
        assert sensor_msg["mac"] == "DC8E952DEA43"
        assert sensor_msg["packet"] == 11
        assert sensor_msg["data"]
        assert sensor_msg["motion"] == 1
        assert sensor_msg["motion timer"] == 1
        assert sensor_msg["illuminance"] == 51.0
        assert sensor_msg["rssi"] == -52

    @pytest.mark.parametrize("mac, aeskey, service_data, weight", [
        (
            "D07B6F27D729", "653b1b10e1cb35e4ac5e60fa45f3bf29",
            "4859044c019a80a275939010f0abc4fadc0600003d29c044", 62.25,
        ),
        (
            "D07B6F391FBC", "20de8dcdeec1f7f748cd481e196cfb9f",
            "4859364d7c3c4c1c3d12a3618cd4bc739c310000c1e68875", 103.4,
        ),
    ])
    def test_Xiaomi_MJTZC02YM(self, mac, aeskey, service_data, weight):
        """Test Xiaomi parser for MJTZC02YM (Smart Scale S200), with data from the tests of xiaomi-ble."""
        mac_bytes = bytes.fromhex(mac)
        payload = bytes.fromhex("1b1695fe" + service_data)
        report = b"\x02\x01\x00\x00" + mac_bytes[::-1] + bytes([len(payload)]) + payload + b"\xc4"
        ble_parser = BleParser(aeskeys={mac_bytes: bytes.fromhex(aeskey)})
        sensor_msg, _ = ble_parser.parse_raw_data(bytes([0x04, 0x3E, len(report)]) + report)

        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["type"] == "MJTZC02YM"
        assert sensor_msg["mac"] == mac
        assert sensor_msg["data"]
        assert sensor_msg["weight"] == weight
        assert sensor_msg["profile id"] == 1
        assert sensor_msg["rssi"] == -60

    def test_obj4e16_MJTZC02YM(self):
        """obj4e16: no weight for MJTZC02YM if the weight is zero or the length is invalid."""
        assert obj4e16(bytes.fromhex("010000000000000000"), "MJTZC02YM") == {}
        assert obj4e16(bytes.fromhex("01"), "MJTZC02YM") == {}
