"""Parser for Aranet BLE advertisements"""
import logging
from struct import unpack

from .helpers import to_unformatted_mac

_LOGGER = logging.getLogger(__name__)


def parse_aranet(self, data: bytes, mac: bytes):
    """Aranet2 parser"""
    if not data[5] & 0x20:
        _LOGGER.debug("Smart Home integrations is not enabled for Aranet2 with MAC %s", to_unformatted_mac(mac))
        return None

    (temp, humi, batt, packet_id) = unpack("<h2xHxB5xB", data[14:28])

    result = {
        "battery": batt,
        "mac": to_unformatted_mac(mac),
        "type": "Aranet2",
        "packet": packet_id,
        "firmware": "Aranet",
        "data": True
    }
    # One of the highest bits is set if there is no valid measurement
    if abs(temp) < 0x4000:
        result["temperature"] = temp / 20
    if not humi & 0x8000:
        result["humidity"] = humi / 10
    return result
