"""Parser for Futula BLE advertisements"""
import logging
from functools import reduce
from operator import xor

from .helpers import to_mac, to_unformatted_mac

_LOGGER = logging.getLogger(__name__)


def parse_futula(self, data: bytes, mac: bytes):
    """Futula parser"""
    # Frame: 0xCA, 0, flag, weight (2 bytes), 3 bytes 0, unit on the display, moving, checksum
    frame = data[10:21]

    if not any(frame):
        # The scale is off
        return None

    if frame[0] != 0xCA or reduce(xor, frame[:10]) != frame[10]:
        if self.report_unknown == "Futula":
            _LOGGER.info(
                "BLE ADV from UNKNOWN Futula DEVICE: MAC: %s, ADV: %s",
                to_mac(mac),
                data.hex()
            )
        return None

    if frame[2] != 0:
        # The flag is only set while the weight is changing, the weight is not reliable in that case
        return None

    # The weight is always in grams, independent of the unit on the display
    weight = int.from_bytes(frame[3:5], "little")
    stabilized = 0 if frame[9] else 1

    # There is no frame counter, so use the weight to filter duplicates
    packet_id = weight << 8 | stabilized
    if self.lpacket_ids.get(mac) == packet_id:
        return None
    self.lpacket_ids[mac] = packet_id

    result = {
        "non-stabilized weight": weight,
        "weight unit": "g",
        "stabilized": stabilized,
        "mac": to_unformatted_mac(mac),
        "type": "Kitchen Scale 5",
        "packet": packet_id,
        "firmware": "Futula",
        "data": True
    }
    if stabilized:
        result.update({"weight": weight})
    return result
