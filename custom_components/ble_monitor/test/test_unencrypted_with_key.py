"""Tests that unencrypted advertisements are ignored when an encryption key is set."""
import struct

from ble_monitor.ble_parser import BleParser

FLAGS = bytes.fromhex("020106")


def _hci_event(mac: bytes, service_data: bytes) -> bytes:
    """Build a legacy HCI LE advertising report with one service data AD structure."""
    adstructs = FLAGS + bytes([len(service_data) + 1, 0x16]) + service_data
    report = b"\x00\x00" + mac[::-1] + bytes([len(adstructs)]) + adstructs + b"\xc4"
    body = b"\x02\x01" + report
    return bytes([0x04, 0x3E, len(body)]) + body


class TestUnencryptedWithKey:
    """Unencrypted advertisements must not bypass a configured encryption key."""

    def test_bthome_v2_unencrypted_ignored_with_key(self):
        """BTHome V2 advertisement without encryption flag for a device with key."""
        mac = bytes.fromhex("5448E68F80A5")
        aeskeys = {mac: bytes.fromhex("231d39c1d7cc1ab1aee224cd096db932")}
        # adv info 0x40 (V2, not encrypted), temperature 99.99 °C, window open
        data = _hci_event(mac, bytes.fromhex("d2fc40020f272d01"))

        assert BleParser().parse_raw_data(data)[0]["temperature"] == 99.99
        assert BleParser(aeskeys=aeskeys).parse_raw_data(data) == (None, None)

    def test_bthome_v1_unencrypted_ignored_with_key(self):
        """BTHome V1 advertisement with the unencrypted UUID for a device with key."""
        mac = bytes.fromhex("5448E68F80A5")
        aeskeys = {mac: bytes.fromhex("231d39c1d7cc1ab1aee224cd096db932")}
        data = _hci_event(mac, bytes.fromhex("1c1823020f27"))

        assert BleParser().parse_raw_data(data)[0]["temperature"] == 99.99
        assert BleParser(aeskeys=aeskeys).parse_raw_data(data) == (None, None)

    def test_xiaomi_unencrypted_ignored_with_key(self):
        """Unencrypted MiBeacon V5 advertisement for a device with key."""
        mac = bytes.fromhex("A4C1380283F4")
        aeskeys = {mac: bytes.fromhex("e9ea895fac7cca6d30532432a516f3a8")}
        # frame control 0x5050 (V5, object and MAC included, not encrypted),
        # LYWSD03MMC, packet id 0x51, temperature 99.9 °C
        data = _hci_event(mac, bytes.fromhex("95fe50505b0551") + mac[::-1] + bytes.fromhex("041002e703"))

        assert BleParser().parse_raw_data(data)[0]["temperature"] == 99.9
        ble_parser = BleParser(aeskeys=aeskeys, filter_duplicates=True)
        assert ble_parser.parse_raw_data(data) == (None, None)
        # The ignored advertisement must not change the duplicate filter state
        assert mac not in ble_parser.lpacket_ids

        # Encrypted advertisements from the same device are still parsed
        encrypted = bytes.fromhex(
            "043e2a02010000f4830238c1a41e0201061a1695fe58585b0550f4830238c1a495ef58763c26000097e2abb5e2"
        )
        sensor_msg, _ = ble_parser.parse_raw_data(encrypted)
        assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
        assert sensor_msg["humidity"] == 46.7

    def test_xiaomi_without_object_preserves_state_with_key(self):
        """An unencrypted report without objects must not suppress an encrypted report."""
        mac = bytes.fromhex("A4C1380283F4")
        aeskeys = {mac: bytes.fromhex("e9ea895fac7cca6d30532432a516f3a8")}
        data = _hci_event(mac, bytes.fromhex("95fe10505b0550") + mac[::-1])
        encrypted = bytes.fromhex(
            "043e2a02010000f4830238c1a41e0201061a1695fe58585b0550f4830238c1a495ef58763c26000097e2abb5e2"
        )

        for has_previous_state in (False, True):
            ble_parser = BleParser(aeskeys=aeskeys, filter_duplicates=True)
            if has_previous_state:
                ble_parser.lpacket_ids[mac] = 0x4F
                ble_parser.adv_priority[mac] = 19
            previous_packet_ids = ble_parser.lpacket_ids.copy()
            previous_priority = ble_parser.adv_priority.copy()

            assert ble_parser.parse_raw_data(data) == (None, None)
            assert ble_parser.lpacket_ids == previous_packet_ids
            assert ble_parser.adv_priority == previous_priority

            # Both reports use packet id 0x50; only the encrypted one may update state.
            sensor_msg, _ = ble_parser.parse_raw_data(encrypted)
            assert sensor_msg["firmware"] == "Xiaomi (MiBeacon V5 encrypted)"
            assert sensor_msg["humidity"] == 46.7

    def test_atc_unencrypted_ignored_with_key(self):
        """Unencrypted ATC custom advertisement for a device with key, sent from another MAC."""
        mac = bytes.fromhex("A4C1388D18B2")
        aeskeys = {mac: bytes.fromhex("b9ea895fac7eea6d30532432a516f3a3")}
        payload = struct.pack("<hHHBBB", 9999, 100, 3000, 100, 0x42, 0)
        data = _hci_event(bytes.fromhex("112233445566"), bytes.fromhex("1a18") + mac[::-1] + payload)

        assert BleParser().parse_raw_data(data)[0]["temperature"] == 99.99
        ble_parser = BleParser(aeskeys=aeskeys)
        assert ble_parser.parse_raw_data(data) == (None, None)
        assert mac not in ble_parser.adv_priority

        # Encrypted ATC advertisements from the device are still parsed
        encrypted = bytes.fromhex("043e1b02010000b2188d38c1a40f0e161a1811d603fbfa7b6dfb1e26fde2")
        sensor_msg, _ = ble_parser.parse_raw_data(encrypted)
        assert sensor_msg["firmware"] == "ATC (Custom encrypted)"
        assert sensor_msg["temperature"] == 23.45
