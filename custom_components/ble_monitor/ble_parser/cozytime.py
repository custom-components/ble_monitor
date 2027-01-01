"""Parser for CozyTime BLE advertisements"""
import logging

from .helpers import to_mac, to_unformatted_mac

_LOGGER = logging.getLogger(__name__)


def parse_cozytime(self, data: bytes, mac: bytes):
    """CozyTime parser"""
    temp = int.from_bytes(data[9:11], "little") / 10 - 40
    humi = data[11]
    batt = data[12]

    if data[8] != 0 or humi > 100 or batt > 100:
        if self.report_unknown == "CozyTime":
            _LOGGER.info(
                "BLE ADV from UNKNOWN CozyTime DEVICE: MAC: %s, ADV: %s",
                to_mac(mac),
                data.hex()
            )
        return None

    return {
        "temperature": round(temp, 1),
        "humidity": humi,
        "battery": batt,
        "mac": to_unformatted_mac(mac),
        "type": "CT01",
        "packet": "no packet id",
        "firmware": "CozyTime",
        "data": True
    }
