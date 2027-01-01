"""Parser for Beckett BLE advertisements"""

import logging
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import List, Optional, Tuple, Type, Union

from .helpers import to_mac, to_unformatted_mac

_LOGGER = logging.getLogger(__name__)

# SEE https://www.bluetooth.com/wp-content/uploads/Files/Specification/HTML/Assigned_Numbers/out/en/Assigned_Numbers.pdf
# R.W. Beckett Corporation      0x061A
MFG_BLE_ID = 0x061A  # 1562
BOOTLOADER_MASK = 0x8000  # 32768
# Product key, name key, connectable flag and advertisement version
BASE_PAYLOAD_LENGTH = 6
# Shortest unwrapped payload with a serial: it ends at offset 20, before the
# connectable flag and the advertisement version
SERIAL_PAYLOAD_LENGTH = 22
# Shortest unwrapped payload with state fields: they end at offset 10, and the
# last two bytes are the connectable flag and the advertisement version
STATE_PAYLOAD_LENGTH = 12


class BeckettException(Exception):
    pass


class BeckettProductKey(IntEnum):
    Unknown = 0
    Genisys75xx = 1
    GenisysOil = 1
    Iot7653 = 2
    Genisys7505 = 3
    LegacyGenisys = 3
    Iot7652 = 4
    BeckettLinkPro = 4
    GenisysGas = 5
    Ofc = 6
    OfcComms = 7
    GenisysDcOil = 8
    GenisysDcComms = 9
    Aquasmart = 10
    AquasmartComms = 11


class Genisys7505EndCause(Enum):
    NoEndCauseReported = "NoEndCauseReported"
    CFHEnded = "CFHEnded"
    FlameLoss = "FlameLoss"
    PumpPrime = "PumpPrime"
    ManualShutdown = "ManualShutdown"
    LowVoltage = "LowVoltage"
    DidNotLight = "DidNotLight"
    FlameEndOfPretime = "FlameEndOfPretime"
    RelayFailure = "RelayFailure"


class GenisysEndCause(IntEnum):
    """End causes shared by GenisysOil and GenisysGas"""

    Running = 0
    ManualShutdown = 1
    TTOpen = 2
    LimitOpen = 3
    PumpPrime = 4
    PowerLoss = 5
    InternalError = 6
    DidNotLight = 7
    FlameEndOfPretime = 8
    FlameInStandby = 9
    BVInStandby = 10
    CAPInStandby = 11
    LowVoltage = 12
    LowVoltageLog = 13
    RelayFailureStage1 = 14
    CAPStuckOpen = 15
    # 16 unused in app
    CAPOpen = 17
    BVOpen = 18
    FlameInPostPurge = 19
    FlameLoss = 20
    RelayFailureStage2 = 21
    RelayFailureStage3 = 22
    FlameShortedMeas = 23
    FlameInInterpurge = 24
    InlinePswOpen = 25
    FlameSenseError = 26
    FlameCurrentOverRange = 27


class GenisysOilState(IntEnum):
    Reset = 0
    Standby = 2
    TransitionToTFI = 3
    RelayTest = 4
    Prepurge = 5
    TFI = 6
    CarryOver = 7
    Run = 9
    PostPurge = 10
    PumpPrime = 11
    Recycle = 12
    Lockout = 13


class GenisysGasState(IntEnum):
    Reset = 0
    Standby = 2
    TransitionToTFI = 3
    RelayTest = 4
    Prepurge = 5
    TFI = 6
    FlameValidation = 7
    Run = 9
    PostPurge = 10
    Interpurge = 12
    Lockout = 13


# Primary and fallback end-cause labels for Genisys7505
_primary_end_causes: List[Optional[Genisys7505EndCause]] = [
    Genisys7505EndCause.NoEndCauseReported,
    Genisys7505EndCause.CFHEnded,
    Genisys7505EndCause.FlameLoss,
    None,
    Genisys7505EndCause.PumpPrime,
    Genisys7505EndCause.ManualShutdown,
    Genisys7505EndCause.LowVoltage,
    Genisys7505EndCause.NoEndCauseReported,
]

_fallback_end_causes: List[Genisys7505EndCause] = [
    Genisys7505EndCause.DidNotLight,
    Genisys7505EndCause.FlameLoss,
    Genisys7505EndCause.FlameEndOfPretime,
    Genisys7505EndCause.RelayFailure,
]


def _choose_end_cause(code: int) -> Genisys7505EndCause:
    """
    - Try primary using lower 3 bits
    - Otherwise use fallback using bits 3–4
    """
    index_primary = code & 0x07
    primary_label = _primary_end_causes[index_primary]
    if primary_label is not None:
        return primary_label
    index_fallback = (code & 0x18) >> 3
    return _fallback_end_causes[index_fallback]


def _get_base_device_product_key(value: int) -> BeckettProductKey:
    """Clears the BOOTLOADER_MASK bit to get the base product key."""
    base_key_value = value & ~BOOTLOADER_MASK
    return BeckettProductKey(base_key_value)


class GenisysLegacyState(IntEnum):
    Standby = 1
    MotorRelayTest = 2
    Prepurge = 3
    TFI = 4
    CarryOver = 5
    Run = 6
    PostPurge = 7
    Recycle = 8
    Lockout = 9
    PumpPrime = 10
    MotorRelayFeedbackTest = 11
    NoIgnitionPrePurge = 12


# Device name keys are only unique in combination with the product key
class GenisysLegacyDeviceNameKey(IntEnum):
    Genisys_7505_7575 = 0
    Genisys_7556 = 64
    Genisys_7559 = 96
    Genisys_7580 = 128


class GenisysOilDeviceNameKey(IntEnum):
    Genisys_7565 = 0
    Genisys_7585 = 1


class GenisysGasDeviceNameKey(IntEnum):
    Genisys_7595 = 0


class OfcDeviceNameKey(IntEnum):
    Ofc_7597 = 0


# Communication modules have one name each, whatever their name key is
_comms_device_names = {
    BeckettProductKey.Iot7653: "Iot_7653",
    BeckettProductKey.BeckettLinkPro: "BeckettLinkPro_7652",
}


# Product keys that are not listed use the LegacyGenisys names,
# None means that the name key is not used to name the product
_device_name_keys = {
    BeckettProductKey.Iot7653: None,
    BeckettProductKey.BeckettLinkPro: None,
    BeckettProductKey.GenisysOil: GenisysOilDeviceNameKey,
    BeckettProductKey.GenisysGas: GenisysGasDeviceNameKey,
    BeckettProductKey.Ofc: OfcDeviceNameKey,
    BeckettProductKey.OfcComms: None,
    BeckettProductKey.GenisysDcOil: None,
    BeckettProductKey.GenisysDcComms: None,
    BeckettProductKey.Aquasmart: None,
    BeckettProductKey.AquasmartComms: None,
}


@dataclass
class BeckettMfgData:
    product_id: BeckettProductKey
    is_bootloader: bool
    device_name_key: Optional[
        Union[
            GenisysLegacyDeviceNameKey,
            GenisysOilDeviceNameKey,
            GenisysGasDeviceNameKey,
            OfcDeviceNameKey,
        ]
    ]
    advertisement_version: int
    connectable: bool
    raw_data: List[int] = field(default_factory=list)
    serial: Optional[int] = None
    # Optional Genisys state fields (LegacyGenisys / GenisysOil / GenisysGas)
    state: Optional[
        Union[GenisysLegacyState, GenisysOilState, GenisysGasState]
    ] = None
    last_end_cause: Optional[Union[Genisys7505EndCause, GenisysEndCause]] = None
    cycle_count: Optional[int] = None
    # True when the state fields above were decoded from the payload
    has_state: bool = False


def unwrap_mfg_data(mfg_data: bytes) -> Optional[BeckettMfgData]:
    """
    - Runs a simple XOR-based unwrapping on the payload
    - Interprets header fields and returns an BeckettMfgData instance
    """
    # Home Assistant passes the whole AD structure: length, type (0xFF),
    # then the manufacturer ID 0x061A. Bleak strips the ID, so data from
    # Bleak needs 2 bytes of padding to line up.
    # Skip length and type; the unwrapping expects to start at the ID.
    wrapped = mfg_data[2:]

    # Perform the XOR "unwrap" loop starting at offset 4
    unwrapped: List[int] = []
    u = wrapped[2]
    o = wrapped[3]
    for idx in range(4, len(wrapped)):
        v = wrapped[idx]
        xored = v ^ (u + (idx - 2)) ^ o
        unwrapped.append(xored & 0xFF)
        u, o = o, v

    buf = bytes(unwrapped)
    length = len(buf)
    if length < BASE_PAYLOAD_LENGTH:
        # The header fields would be empty, or overlap each other
        raise ValueError(f"Beckett payload is too short: {length} bytes")

    # The last byte is advertisementVersion
    adv_version = buf[-1]
    serial_num: Optional[int] = None
    if adv_version == 1 and length >= SERIAL_PAYLOAD_LENGTH:
        serial_num = int.from_bytes(buf[16:20], "big")

    # Read D = uint16 at offset 0 (big-endian)
    D = int.from_bytes(buf[0:2], "big")
    product_key = _get_base_device_product_key(D)
    is_boot = bool(D & BOOTLOADER_MASK)
    _device_name_key = int.from_bytes(buf[2:4], "big")

    name_keys = _device_name_keys.get(product_key, GenisysLegacyDeviceNameKey)

    return BeckettMfgData(
        product_id=product_key,
        is_bootloader=is_boot,
        device_name_key=(
            _enum_or_none(name_keys, _device_name_key) if name_keys else None
        ),
        advertisement_version=adv_version,
        connectable=(buf[-2] == 0),
        raw_data=unwrapped,
        serial=serial_num,
    )


def _enum_or_none[E: IntEnum](enum_cls: Type[E], value: int) -> Optional[E]:
    """
    Returns None for a value the enum does not define, so that one unknown
    field does not discard the rest of the advertisement.
    """
    try:
        return enum_cls(value)
    except ValueError:
        _LOGGER.debug("Unknown %s value: %s", enum_cls.__name__, value)
        return None


_genisys_states = {
    BeckettProductKey.GenisysOil: GenisysOilState,
    BeckettProductKey.GenisysGas: GenisysGasState,
}


def _parse_legacy_genisys_state(info: BeckettMfgData) -> Optional[BeckettMfgData]:
    if (
        info.product_id == BeckettProductKey.LegacyGenisys
        and not info.is_bootloader
        and len(info.raw_data) >= STATE_PAYLOAD_LENGTH
    ):
        raw = info.raw_data
        state = int.from_bytes(bytes(raw[4:6]), "big")
        end_cause_code = int.from_bytes(bytes(raw[6:8]), "big")
        cycle_ct = int.from_bytes(bytes(raw[8:10]), "big")

        info.state = _enum_or_none(GenisysLegacyState, state)
        info.last_end_cause = _choose_end_cause(end_cause_code)
        info.cycle_count = cycle_ct
        info.has_state = True
        return info

    return None


def _parse_genisys_state(info: BeckettMfgData) -> Optional[BeckettMfgData]:
    """GenisysOil and GenisysGas only differ in their states"""
    state_enum = _genisys_states.get(info.product_id)
    if (
        state_enum is not None
        and not info.is_bootloader
        and len(info.raw_data) >= STATE_PAYLOAD_LENGTH
    ):
        raw = info.raw_data
        state = int.from_bytes(bytes(raw[4:6]), "big")
        end_cause_code = int.from_bytes(bytes(raw[6:8]), "big")
        cycle_ct = int.from_bytes(bytes(raw[8:10]), "big")

        info.state = _enum_or_none(state_enum, state)
        info.last_end_cause = _enum_or_none(GenisysEndCause, end_cause_code)
        info.cycle_count = cycle_ct
        info.has_state = True
        return info

    return None


def parse_mfg_data(raw_bytes: bytes) -> BeckettMfgData:
    """
    Parses manufacturer-specific advertisement data.
    Returns a BeckettMfgData instance with parsed fields,
    including state information for LegacyGenisys, GenisysOil and GenisysGas devices.
    """
    mfg_info = unwrap_mfg_data(raw_bytes)

    extended = _parse_legacy_genisys_state(mfg_info)
    if extended is not None:
        return extended

    extended_genisys = _parse_genisys_state(mfg_info)
    return extended_genisys if extended_genisys is not None else mfg_info


def _has_state_decoder(product_id: BeckettProductKey) -> bool:
    return (
        product_id == BeckettProductKey.LegacyGenisys or product_id in _genisys_states
    )


def _has_unknown_value(mfg: BeckettMfgData) -> bool:
    """True when a name key, state or end cause could not be named"""
    has_name_keys = (
        _device_name_keys.get(mfg.product_id, GenisysLegacyDeviceNameKey) is not None
    )
    if has_name_keys and mfg.device_name_key is None:
        return True
    return mfg.has_state and (mfg.state is None or mfg.last_end_cause is None)


def _state_labels(mfg: BeckettMfgData) -> Tuple[Optional[str], Optional[str]]:
    """
    Returns the state and last end cause to report. Home Assistant keeps the
    previous value of a sensor when it receives None, so a state that can't be
    named is reported explicitly.
    """
    if _has_state_decoder(mfg.product_id) and mfg.is_bootloader:
        return "Bootloader", "Bootloader"
    if not mfg.has_state:
        return None, None
    return (
        mfg.state.name if mfg.state is not None else "Unknown",
        mfg.last_end_cause.name if mfg.last_end_cause is not None else "Unknown",
    )


def _cast_hass_output(mfg: BeckettMfgData) -> dict:
    """
    Home Assistant creates a sensor for every key in the result, so values a
    product can't report are left out.
    """
    result = {
        "firmware": "Beckett",
        "data": True,
        "packet": "no packet id",
        "type": mfg.product_id.name,
        "burner_product": mfg.product_id.name,
        "burner_serial": mfg.serial,
        "burner_is_bootloader": mfg.is_bootloader,
        "burner_advertisement_version": mfg.advertisement_version,
        "burner_connectable": mfg.connectable,
    }

    device_name = (
        mfg.device_name_key.name
        if mfg.device_name_key is not None
        else _comms_device_names.get(mfg.product_id)
    )
    if device_name is not None:
        result["burner_device"] = device_name

    if _has_state_decoder(mfg.product_id):
        state, last_end_cause = _state_labels(mfg)
        result.update(
            {
                "burner_state": state,
                "burner_last_end_cause": last_end_cause,
                "burner_cycle_count": mfg.cycle_count,
            }
        )
    return result


# HomeAssistant integration
def parse_beckett(self, data: str, mac: bytes):
    """RW Beckett Corp parser: MyTechnician, BeckettLink Pro 7652a, Genisys"""

    def log_unknown():
        if self.report_unknown == "Beckett":
            _LOGGER.info(
                "BLE ADV from UNKNOWN Beckett DEVICE: MAC: %s, ADV: %s",
                to_mac(mac),
                data.hex(),
            )

    try:
        mfg_data: BeckettMfgData = parse_mfg_data(data)
    except (IndexError, ValueError):
        # Unknown product key or a payload that is too short
        log_unknown()
        return None

    if mfg_data.product_id == BeckettProductKey.Unknown:
        log_unknown()
        return None

    if _has_unknown_value(mfg_data):
        log_unknown()

    _LOGGER.debug(f"Parsed Beckett Genisys ADV: {mfg_data}")
    result = _cast_hass_output(mfg_data)
    result.update(
        {
            "mac": to_unformatted_mac(mac),
        }
    )
    return result
