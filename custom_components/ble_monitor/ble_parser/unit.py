"""Parser for UNI-T BLE advertisements"""
import logging

from .helpers import to_mac, to_unformatted_mac

_LOGGER = logging.getLogger(__name__)


def parse_unit(self, data: bytes, mac: bytes):
    """UNI-T parser"""
    result = None

    # The wind speed is sent as text and always in m/s, independent of the unit on the display
    if len(data) == 21 and data[4:7] == b"\x10\x05\x37" and data[13:16] == b"M/S":
        if sum(data[2:19]) != int.from_bytes(data[19:21], "big"):
            _LOGGER.debug("Invalid checksum for UNI-T device, adv: %s", data.hex())
            return None
        try:
            result = {"speed": float(data[7:13])}
        except ValueError:
            _LOGGER.debug("No valid wind speed for UNI-T device, adv: %s", data.hex())
            return None

    if result is None:
        if self.report_unknown == "UNI-T":
            _LOGGER.info(
                "BLE ADV from UNKNOWN UNI-T DEVICE: MAC: %s, ADV: %s",
                to_mac(mac),
                data.hex()
            )
        return None

    result.update({
        "mac": to_unformatted_mac(mac),
        "type": "UT363BT",
        "packet": "no packet id",
        "firmware": "UNI-T",
        "data": True
    })
    return result
