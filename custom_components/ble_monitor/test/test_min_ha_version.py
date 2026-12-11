"""Tests for the minimum Home Assistant version guard."""

import pytest

from ble_monitor import _check_ha_version


def test_check_ha_version_accepts_supported_versions() -> None:
    _check_ha_version("2026.8.0")
    _check_ha_version("2026.8.1")
    _check_ha_version("2026.9.0b1")
    _check_ha_version("2027.1.0")


def test_check_ha_version_rejects_older_versions() -> None:
    with pytest.raises(ImportError, match=r"requires Home Assistant 2026\.8\.0 or newer"):
        _check_ha_version("2026.7.9")
    with pytest.raises(ImportError, match=r"requires Home Assistant 2026\.8\.0 or newer"):
        _check_ha_version("2025.12.0")
