"""BT helpers for ble_monitor."""
import logging
import time

import pyric.utils.rfkill as rfkill
from btsocket import btmgmt_protocol, btmgmt_sync
from btsocket.btmgmt_socket import BluetoothSocketError

_LOGGER = logging.getLogger(__name__)


# check rfkill state
def rfkill_list_bluetooth(hci):
    """Execute the rfkill list bluetooth command."""
    hci_idx = f'hci{hci}'
    rfkill_dict = rfkill.rfkill_list()
    try:
        rfkill_hci_state = rfkill_dict[hci_idx]
    except KeyError:
        _LOGGER.error('RF kill switch check failed - no data for %s. Available data: %s', hci_idx, rfkill_dict)
        return None, None
    soft_block = rfkill_hci_state["soft"]
    hard_block = rfkill_hci_state["hard"]
    return soft_block, hard_block


def mgmt_send(*args, attempts=3):
    """Send a BlueZ mgmt command, retrying when btsocket can't parse a reply."""
    for attempt in range(1, attempts + 1):
        try:
            return btmgmt_sync.send(*args)
        except ValueError as error:
            # btsocket raises ValueError on mgmt events newer than its enums,
            # e.g. "47 is not a valid Events". Such events are unrelated to our command.
            if attempt == attempts:
                raise
            _LOGGER.debug("Retrying %s after unknown mgmt data: %s", args[0], error)


class MGMTBluetoothCtl:
    """Class to control interfaces using the BlueZ management API"""

    def __init__(self, hci=None):
        self.idx = None
        self.mac = None
        self._hci = hci
        self.presented_list = {}
        idxdata = mgmt_send('ReadControllerIndexList', None)
        if idxdata.event_frame.status.value != 0x00:  # 0x00 - Success
            _LOGGER.error(
                "Unable to get hci controllers index list! Event frame status: %s",
                idxdata.event_frame.status,
            )
            return
        if idxdata.cmd_response_frame.num_controllers == 0:
            _LOGGER.warning("There are no BT controllers present in the system!")
            return
        hci_idx_list = getattr(idxdata.cmd_response_frame, "controller_index[i]")
        for idx in hci_idx_list:
            hci_info = mgmt_send('ReadControllerInformation', idx)
            _LOGGER.debug(hci_info)
            # bit 9 == LE capability (https://github.com/bluez/bluez/blob/master/doc/mgmt-api.txt)
            bt_le = bool(
                hci_info.cmd_response_frame.supported_settings & 0b000000001000000000
            )
            if bt_le is not True:
                _LOGGER.warning(
                    "hci%i (%s) have no BT LE capabilities and will be ignored.",
                    idx,
                    hci_info.cmd_response_frame.address,
                )
                continue
            self.presented_list[idx] = hci_info.cmd_response_frame.address
            if hci == idx:
                self.idx = idx
                self.mac = hci_info.cmd_response_frame.address

    @property
    def powered(self):
        """Powered state of the interface"""
        if self.idx is not None:
            response = mgmt_send('ReadControllerInformation', self.idx)
            return response.cmd_response_frame.current_settings.get(
                btmgmt_protocol.SupportedSettings.Powered
            )
        return None

    @powered.setter
    def powered(self, new_state):
        response = mgmt_send('SetPowered', self.idx, int(new_state is True))
        if response.event_frame.status.value == 0x00:  # 0x00 - Success
            return True
        return False


# True when the last hci_get_mac() could not read the adapters (not "none found")
BT_DISCOVERY_FAILED = False


# Bluetooth interfaces available on the system
def hci_get_mac(iface_list=None):
    """Get dict of available bluetooth interfaces, returns hci and mac."""
    global BT_DISCOVERY_FAILED  # pylint: disable=global-statement
    BT_DISCOVERY_FAILED = False
    # Result example: {0: 'F2:67:F3:5B:4D:FC', 1: '00:1A:7D:DA:71:11'}
    try:
        btctl = MGMTBluetoothCtl()
    except BluetoothSocketError as error:
        _LOGGER.debug("BluetoothSocketError: %s", error)
        return {}
    except (NameError, ValueError) as error:  # btsocket raises NameError on a failed command
        _LOGGER.warning("Could not read the Bluetooth adapters: %s", error)
        BT_DISCOVERY_FAILED = True
        return {}
    q_iface_list = iface_list or [0]
    btaddress_dict = {}
    for hci_idx in q_iface_list:
        try:
            btaddress_dict[hci_idx] = btctl.presented_list[hci_idx]
        except KeyError:
            pass
    return btaddress_dict


def reset_bluetooth(hci):
    """Resetting the Bluetooth adapter."""
    _LOGGER.debug("Power cycling Bluetooth adapter hci%i", hci)
    try:
        _power_cycle(hci)
    except (BluetoothSocketError, NameError, OSError, ValueError) as error:
        # Raised here it would stop the HCIdump thread; the next scan period tries again
        _LOGGER.error("Power cycling Bluetooth adapter hci%i failed: %s", hci, error)


def _power_cycle(hci):
    """Power cycle the Bluetooth adapter, raising when mgmt commands fail."""
    soft_block, hard_block = rfkill_list_bluetooth(hci)
    if soft_block is True:
        _LOGGER.warning("Bluetooth adapter hci%i is soft blocked!", hci)
        return
    if hard_block is True:
        _LOGGER.warning("Bluetooth adapter hci%i is hard blocked!", hci)
        return

    adapter = MGMTBluetoothCtl(hci)

    if adapter.mac is None:
        _LOGGER.error(
            "hci%i seems not to exist (anymore), check BT interface mac address in your settings. "
            "Available adapters: %s ",
            hci,
            adapter.presented_list,
        )
        return

    pstate_before = adapter.powered
    if pstate_before is True:
        _LOGGER.debug("Current power state of bluetooth adapter is ON.")
        adapter.powered = False
        time.sleep(2)
    elif pstate_before is False:
        _LOGGER.warning(
            "Current power state of bluetooth adapter hci%i is OFF, trying to turn it back ON.",
            hci
        )
    else:
        _LOGGER.debug(
            "Power state of bluetooth adapter could not be determined."
        )
        return

    adapter.powered = True
    time.sleep(3)

    # Check the state after the reset
    pstate_after = adapter.powered
    if pstate_after is True:
        if pstate_before is False:
            _LOGGER.warning("Bluetooth adapter hci%i successfully turned back ON.", hci)
        else:
            _LOGGER.debug("Power state of bluetooth adapter is ON after power cycle.")
    elif pstate_after is False:
        _LOGGER.warning(
            "Power state of bluetooth adapter hci%i is OFF after power cycle.",
            hci
        )
    else:
        _LOGGER.debug(
            "Power state of bluetooth adapter could not be determined after power cycle."
        )


BT_INTERFACES = hci_get_mac([0, 1, 2, 3])
if BT_INTERFACES:
    DEFAULT_BT_INTERFACE = list(BT_INTERFACES.items())[0][1]
    DEFAULT_HCI_INTERFACE = list(BT_INTERFACES.items())[0][0]
    BT_MULTI_SELECT = {value: f'{value} (hci{key})' for (key, value) in BT_INTERFACES.items()}
else:
    DEFAULT_BT_INTERFACE = "disable"
    DEFAULT_HCI_INTERFACE = "disable"
    BT_MULTI_SELECT = {}
    _LOGGER.debug(
        "No Bluetooth LE adapter found. Make sure Bluetooth is installed on your system."
    )
BT_MULTI_SELECT["disable"] = "Don't use Bluetooth adapter"
