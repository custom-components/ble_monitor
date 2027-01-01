"""Parser for BM6 battery monitor BLE advertisements"""
import logging

from Cryptodome.Cipher import AES

from .helpers import to_unformatted_mac

_LOGGER = logging.getLogger(__name__)

# All BM6 devices use the same key, with an IV of zeros
BM6_KEY = b"leagend\xff\xfe0100009"


def parse_bm6(self, data: bytes, mac: bytes):
    """BM6 parser"""
    decrypted = AES.new(BM6_KEY, AES.MODE_CBC, iv=bytes(16)).decrypt(data[2:18])

    # The data starts with the MAC address, other devices are ignored
    if decrypted[:6] != mac:
        return None

    batt = decrypted[8]
    if batt > 100:
        _LOGGER.debug("Invalid battery percentage for BM6: %s", batt)
        return None

    return {
        "battery": batt,
        "mac": to_unformatted_mac(mac),
        "type": "BM6",
        "packet": "no packet id",
        "firmware": "BM6",
        "data": True
    }
