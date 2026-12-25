"""Tests for the Bluetooth adapter helpers."""
from unittest.mock import Mock, patch

import pytest

from ble_monitor import bt_helpers

UNKNOWN_EVENT = ValueError("47 is not a valid Events")


def test_mgmt_send_retries_after_unknown_event():
    """A mgmt event btsocket doesn't know is retried instead of raised."""
    reply = Mock()
    with patch.object(bt_helpers.btmgmt_sync, "send", side_effect=[UNKNOWN_EVENT, reply]) as send:
        assert bt_helpers.mgmt_send("ReadControllerIndexList", None) is reply
    assert send.call_count == 2


def test_mgmt_send_gives_up_after_attempts():
    """The error is raised again once all attempts fail."""
    with patch.object(bt_helpers.btmgmt_sync, "send", side_effect=UNKNOWN_EVENT) as send:
        with pytest.raises(ValueError):
            bt_helpers.mgmt_send("ReadControllerIndexList", None)
    assert send.call_count == 3


def test_hci_get_mac_returns_empty_on_unknown_event():
    """The adapter probe at import time never raises on unknown mgmt events."""
    with patch.object(bt_helpers.btmgmt_sync, "send", side_effect=UNKNOWN_EVENT):
        assert bt_helpers.hci_get_mac([0, 1]) == {}
    assert bt_helpers.BT_DISCOVERY_FAILED is True


def test_hci_get_mac_resets_failed_flag_on_success():
    """A later successful probe clears the failed flag."""
    bt_helpers.BT_DISCOVERY_FAILED = True
    ctl = Mock(presented_list={0: "AA:BB:CC:DD:EE:FF"})
    with patch.object(bt_helpers, "MGMTBluetoothCtl", return_value=ctl):
        assert bt_helpers.hci_get_mac([0]) == {0: "AA:BB:CC:DD:EE:FF"}
    assert bt_helpers.BT_DISCOVERY_FAILED is False


def test_reset_bluetooth_logs_instead_of_raising(caplog):
    """A failed power cycle is logged, it doesn't stop the HCIdump thread."""
    with patch.object(bt_helpers, "rfkill_list_bluetooth", return_value=(False, False)), \
            patch.object(bt_helpers.btmgmt_sync, "send", side_effect=UNKNOWN_EVENT):
        bt_helpers.reset_bluetooth(0)
    assert "Power cycling Bluetooth adapter hci0 failed" in caplog.text


def test_hci_get_mac_returns_empty_on_failed_command():
    """btsocket raises NameError when a mgmt command is rejected."""
    with patch.object(bt_helpers.btmgmt_sync, "send", side_effect=NameError("PermissionDenied")):
        assert bt_helpers.hci_get_mac([0]) == {}
    assert bt_helpers.BT_DISCOVERY_FAILED is True


@pytest.mark.parametrize("error", [NameError("Busy"), PermissionError("/dev/rfkill")])
def test_reset_bluetooth_handles_failed_command_and_rfkill(error, caplog):
    """A rejected mgmt command or unreadable rfkill doesn't stop the HCIdump thread."""
    with patch.object(bt_helpers, "rfkill_list_bluetooth", side_effect=error):
        bt_helpers.reset_bluetooth(0)
    assert "Power cycling Bluetooth adapter hci0 failed" in caplog.text
