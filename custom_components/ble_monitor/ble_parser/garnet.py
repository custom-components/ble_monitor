"""Parser for Garnet SeeLevel II 709-BTP7 BLE advertisements"""
import logging

from .helpers import to_unformatted_mac

_LOGGER = logging.getLogger(__name__)

# Order of the tanks in the advertisement
TANKS = [
    "fresh tank",
    "grey tank",
    "black tank",
    "fresh tank 2",
    "grey tank 2",
    "black tank 2",
    "grey tank 3",
    "lpg tank",
]


def parse_garnet(self, data: bytes, mac: bytes):
    """Garnet parser"""
    result = {"voltage": data[15] / 10}

    for tank, level in zip(TANKS, data[7:15]):
        # Values above 100 are errors, or tanks that are not connected (102) or disabled (110)
        if level <= 100:
            result[tank] = level
        else:
            _LOGGER.debug("Garnet SeeLevel II 709-BTP7 is reporting code %s for %s", level, tank)

    result.update({
        "mac": to_unformatted_mac(mac),
        "type": "SeeLevel II 709-BTP7",
        "packet": "no packet id",
        "firmware": "Garnet",
        "data": True
    })
    return result
