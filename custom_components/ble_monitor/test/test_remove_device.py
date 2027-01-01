"""Tests for removing devices when discovery is disabled."""
import pytest
from ble_monitor.ble_parser import BleParser
from ble_monitor.const import CONFIG_IS_FLOW, DOMAIN
from homeassistant.const import CONF_DEVICES, CONF_DISCOVERY
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant.common import MockConfigEntry

from ble_monitor import async_remove_config_entry_device

MAC = "A4:C1:38:50:5C:7E"
OTHER_MAC = "A4:C1:38:00:00:01"


@pytest.mark.parametrize("is_flow, discovery, expected", [
    (True, False, [OTHER_MAC]),
    (True, True, [MAC, OTHER_MAC]),  # keep the settings, the device can be discovered again
    (False, False, [MAC, OTHER_MAC]),  # the devices are configured in YAML
])
async def test_remove_device(hass, is_flow, discovery, expected):
    """A removed device is also removed from the configuration if discovery is disabled."""
    entry = MockConfigEntry(domain=DOMAIN, options={
        CONFIG_IS_FLOW: is_flow,
        CONF_DISCOVERY: discovery,
        CONF_DEVICES: [{"mac": MAC}, {"mac": OTHER_MAC}],
    })
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, MAC)}
    )

    assert await async_remove_config_entry_device(hass, entry, device)
    assert [dev["mac"] for dev in entry.options[CONF_DEVICES]] == expected


@pytest.mark.parametrize("service_data", [
    "191695fe58585b05a67e5c5038c1a4eb2cbc63961e010038ce",  # MiBeacon
    "1116d2fc41a47266c95f730011223378237214",  # BTHome
])
@pytest.mark.parametrize("discovery, whitelist, logged", [
    (True, [], True),
    (False, [], False),
    (False, [bytes.fromhex("a4c138505c7e")], True),
])
def test_missing_key_message(service_data, discovery, whitelist, logged, caplog):
    """A missing key is only logged for devices that are not ignored."""
    payload = bytes.fromhex(service_data)
    payload = bytes([len(payload) - 1]) + payload[1:]
    report = b"\x02\x01\x00\x00" + bytes.fromhex("7e5c5038c1a4") + bytes([len(payload)]) + payload + b"\xc4"
    parser = BleParser(discovery=discovery, sensor_whitelist=whitelist)
    parser.parse_raw_data(bytes([0x04, 0x3E, len(report)]) + report)
    assert ("No encryption key found" in caplog.text) is logged
