"""Helpers for bleparser"""
import logging
from uuid import UUID

_LOGGER = logging.getLogger(__name__)


def to_uuid(uuid: bytes) -> str:
    """Return formatted UUID"""
    return str(UUID(''.join(f'{i:02X}' for i in uuid)))


def to_mac(addr: bytes) -> str:
    """Return formatted MAC address"""
    return ':'.join(f'{i:02X}' for i in addr)


def to_unformatted_mac(addr: bytes) -> str:
    """Return unformatted MAC address"""
    return ''.join(f'{i:02X}' for i in addr[:])


def is_unencrypted_with_key(self, mac: bytes, firmware: str) -> bool:
    """Return True if an unencrypted advertisement must be dropped.

    An encryption key is configured for this MAC address, so the device is
    expected to send encrypted advertisements. Anyone in radio range can send
    an unencrypted advertisement with the same MAC address, so accepting it
    would let them bypass the encryption key.
    """
    if mac not in self.aeskeys:
        return False
    if mac not in self.unencrypted_message:
        _LOGGER.warning(
            "Ignoring unencrypted %s advertisement from %s, because an encryption "
            "key is configured for this device. Remove the encryption key if the "
            "device does not use encryption anymore",
            firmware,
            to_mac(mac),
        )
        self.unencrypted_message.append(mac)
    return True
