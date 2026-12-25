"""Parser for Switchbot BLE advertisements"""
import logging
from struct import unpack

from .helpers import to_mac, to_unformatted_mac

_LOGGER = logging.getLogger(__name__)


def parse_switchbot_outdoor_meter(self, data: bytes, mac: bytes):
    """Parser for the manufacturer specific data of the Switchbot Outdoor Meter"""
    if len(data) != 16 or data[4:10] != mac:
        _LOGGER.debug("Invalid manufacturer specific data for Switchbot Outdoor Meter: %s", data.hex())
        return None

    (temp_frac, temp_int, humi) = data[12:15]
    temp = (temp_int & 127) + (temp_frac & 15) / 10
    if temp_int & 128 == 0:
        # Negative temperature
        temp = -1 * temp

    return {
        "temperature": temp,
        "humidity": humi & 127,
        "mac": to_unformatted_mac(mac),
        "type": "Outdoor Meter",
        "packet": "no packet id",
        "firmware": "Switchbot",
        "data": True
    }


def parse_switchbot(self, data: bytes, mac: bytes, man_spec_data_list=None):
    """Switchbot parser"""
    msg_length = len(data)
    device_id = data[4]

    if msg_length == 10 and device_id in [0x54, 0x69]:
        xvalue = data[6:10]
        (batt, temp_frac, temp_int, humi) = unpack("<BBBB", xvalue)
        batt = (batt & 127)

        temp_sign = temp_int & 128
        temp = float(temp_int & 127) + float((temp_frac & 15) / 10.0)
        if temp_sign == 0:
            # Negative temperature
            temp = -1 * temp

        humi = (humi & 127)
        if device_id == 0x54:
            device_type = "Meter TH S1"
        elif device_id == 0x69:
            device_type = "Meter TH plus"
        else:
            device_type = "unknown"
        firmware = "Switchbot"
        result = {
            "temperature": temp,
            "humidity": humi,
            "battery": batt
        }
    elif msg_length == 7 and device_id == 0x77:
        # The service data only has the battery, temperature and humidity are in the manufacturer specific
        # data. Remember the MAC address, as this data can be sent in a separate advertisement.
        self.switchbot_outdoor_meters.add(mac)
        device_type = "Outdoor Meter"
        firmware = "Switchbot"
        result = {"battery": data[6] & 127}
        for man_spec_data in man_spec_data_list or []:
            if man_spec_data[2:4] == b"\x69\x09":
                result.update(parse_switchbot_outdoor_meter(self, man_spec_data, mac) or {})
    else:
        device_type = "unknown"

    if device_type == "unknown":
        if self.report_unknown == "Switchbot":
            _LOGGER.info(
                "BLE ADV from UNKNOWN Switchbot DEVICE: MAC: %s, ADV: %s",
                to_mac(mac),
                data.hex()
            )
        return None

    result.update({
        "mac": to_unformatted_mac(mac),
        "type": device_type,
        "packet": "no packet id",
        "firmware": firmware,
        "data": True
    })
    return result
