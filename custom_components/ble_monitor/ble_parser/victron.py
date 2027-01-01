"""Parser for Victron Instant readout BLE advertisements"""
import logging

from Cryptodome.Cipher import AES

from .helpers import to_mac, to_unformatted_mac

_LOGGER = logging.getLogger(__name__)


def read_bits(data: bytes, start: int, length: int, signed: bool = False):
    """Read a value at a bit position, the result is None if the value is not available."""
    value = (int.from_bytes(data, "little") >> start) & ((1 << length) - 1)
    not_available = (1 << (length - 1 if signed and length == 16 else length)) - 1
    if start + length > len(data) * 8 or value == not_available:
        return None
    if signed and value >> (length - 1):
        value -= 1 << length
    return value


def parse_solar_charger(data: bytes):
    """Parse the record of a solar charger"""
    return "Solar Charger", {
        "voltage": (read_bits(data, 16, 16, True), 100),
        "current": (read_bits(data, 32, 16, True), 10),
        "energy": (read_bits(data, 48, 16), 100),
        "power": (read_bits(data, 64, 16), 1),
    }


def parse_battery_monitor(data: bytes):
    """Parse the record of a battery monitor"""
    return "Battery Monitor", {
        "voltage": (read_bits(data, 16, 16, True), 100),
        "current": (read_bits(data, 66, 22, True), 1000),
        "battery": (read_bits(data, 108, 10), 10),
    }


RECORD_TYPES = {
    0x01: parse_solar_charger,
    0x02: parse_battery_monitor,
}


def parse_victron(self, data: bytes, mac: bytes):
    """Victron parser"""
    # Data: product advertisement (4 bytes), record type, nonce (2 bytes), first byte of the key, encrypted record
    record_type = data[8]
    if record_type not in RECORD_TYPES:
        if self.report_unknown == "Victron":
            _LOGGER.info("BLE ADV from UNKNOWN Victron DEVICE: MAC: %s, ADV: %s", to_mac(mac), data.hex())
        return None

    key = self.aeskeys.get(mac)
    if key is None or len(key) != 16 or key[0] != data[11]:
        if mac not in self.no_key_message and (self.discovery or mac in self.sensor_whitelist):
            _LOGGER.error(
                "%s encryption key found for Victron device with MAC %s", "No" if key is None else "Wrong", to_mac(mac)
            )
            self.no_key_message.append(mac)
        return None

    # The nonce changes with every new measurement
    packet_id = int.from_bytes(data[9:11], "little")
    if self.lpacket_ids.get(mac) == packet_id and self.filter_duplicates:
        return None
    self.lpacket_ids[mac] = packet_id

    # AES-CTR, the nonce is followed by a counter that starts at 0
    record = AES.new(key, AES.MODE_CTR, nonce=data[9:11] + bytes(13)).decrypt(data[12:])
    device_type, readings = RECORD_TYPES[record_type](record)

    result = {
        measurement: value / factor for measurement, (value, factor) in readings.items() if value is not None
    }
    if "power" in result:
        result["power unit"] = "W"
    result.update({
        "mac": to_unformatted_mac(mac),
        "type": f"Victron {device_type}",
        "packet": packet_id,
        "firmware": "Victron",
        "data": True
    })
    return result
