"""Test that an adapter without supported commands doesn't stop the scanner."""
import socket
from unittest.mock import Mock, patch

from ble_monitor.const import (CONF_ACTIVE_SCAN, CONF_BT_AUTO_RESTART,
                               CONF_BT_INTERFACE, CONF_HCI_INTERFACE,
                               CONF_REPORT_UNKNOWN)
from homeassistant.const import CONF_DEVICES, CONF_DISCOVERY

from ble_monitor import HCIdump

# Response to LE Read Local Supported Features
LE_FEATURES = bytes.fromhex("040e0c01032000ff00000000000000")


def test_missing_supported_commands(caplog):
    """The scanner tries again in the next scan period."""
    hcidump = HCIdump({
        CONF_ACTIVE_SCAN: False,
        CONF_BT_AUTO_RESTART: False,
        CONF_BT_INTERFACE: ["00:15:E9:7B:5F:83"],
        CONF_DEVICES: [],
        CONF_DISCOVERY: True,
        CONF_HCI_INTERFACE: [0],
        CONF_REPORT_UNKNOWN: False,
    }, {"binary": Mock(), "measuring": Mock(), "tracker": Mock()})
    hcidump._joining = True
    adapter, scanner = socket.socketpair()
    scanner.setblocking(False)
    adapter.send(LE_FEATURES)

    with adapter, patch("ble_monitor.aiobs.create_bt_socket", return_value=scanner), patch.object(
        HCIdump, "_schedule_scan_retry", lambda self: self._event_loop.call_soon(self._event_loop.stop)
    ):
        hcidump.run()

    assert "Error while sending scan request on hci0" in caplog.text
