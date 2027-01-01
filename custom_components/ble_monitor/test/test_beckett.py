"""The tests for the Beckett ble_parser."""

import asyncio
import logging
from types import SimpleNamespace

import pytest
from ble_monitor.ble_parser import BleParser
from ble_monitor.const import SENSOR_TYPES
from ble_monitor.sensor import BLEupdater, OilBurnerStateSensor
from homeassistant.const import CONF_DEVICES

MFG_BLE_PREFIX = [0x06, 0x1A]  # 0x061A aka 1562
MFG_ID = 0x061A


def unhex(data_string):
    return bytes(bytearray.fromhex(data_string))


# [NEW] Device F5:42:81:A8:14:8E rwb_77100200426

# USE sudo hcidump -x -R -m=0x061a

INPUT_PACKET = "043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC408C0CD0BDECD2BB3DA6582F160611063411B615029"

# The packet above, re-encoded with product key 6308 (not supported,
# reported in issue #1501)
UNKNOWN_PRODUCT_PACKET = "043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCDCB757EBB645FBB4FE1E143F1D537E1A8AA61582A931"

UNKNOWN_PRODUCT_LOG = (
    "BLE ADV from UNKNOWN Beckett DEVICE: MAC: F5:42:81:A8:14:8E, "
    "ADV: 1bff1a0606ccdcb757ebb645fbb4fe1e143f1d537e1a8aa61582a931"
)

# INPUT_PACKET, re-encoded with product key 0
PRODUCT_KEY_ZERO_PACKET = "043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC40BC3D31AC1E3288AE67083FD6F62E29662E5BE4591"

# Beckett manufacturer record with only two bytes after the company id
SHORT_PACKET = "043E15020100018E14A88142F50902010605FF1A060102BC"

# The packet above, re-encoded as a GenisysOil (product key 1) Genisys 7565
# in bootloader mode
OIL_BOOTLOADER_PACKET = "043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CC448AC24D85D855A0FB82850A998029B88349F3818811"

# Re-encoded GenisysOil in state 8, which GenisysOilState does not define
OIL_UNKNOWN_STATE_PACKET = "043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC40AC2CD05D9D422F8070317062036074F541A5F6F18"

# Re-encoded GenisysOil with end cause 16, which GenisysEndCause skips
OIL_UNKNOWN_END_CAUSE_PACKET = "043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC40AC2CD05D8D524FF02090611042530074573058C91"

# INPUT_PACKET, re-encoded with state 99, which GenisysLegacyState does not define
LEGACY_UNKNOWN_STATE_PACKET = "043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC408C0CD0BBCAF6B9DB41DDCF71C1B361B535115725F"

# Re-encoded GenisysOil with name key 1 (Genisys 7585)
OIL_7585_PACKET = "043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC40AC2CC04DED221F907021606233501465324605A2C"

# Re-encoded GenisysGas (product key 5, Genisys 7595): packet, state
GAS_PACKETS = [
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC40EC6D519C2E33CD540A1EC43B8EB22DFEB35195263", "FlameValidation"),
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC40EC6D519CCED2CDF3AD19649ECB5488FD55B9DEC59", "Run"),
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC40EC6D519C9E82ED833D79772D456B3DB1CDEC337EC", "Interpurge"),
]

# Re-encoded GenisysGas in bootloader mode
GAS_BOOTLOADER_PACKET = "043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CC448EC65599CC6DACDFBA5196C96CB5C80FD5DB1DECD9"

# Re-encoded product keys without state decoding: packet, product, device
STATELESS_PACKETS = [
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC409C1CF08D7C733E60AF8EFE917EEC6C61EE9F60905", "Iot7653", "Iot_7653"),
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC409C18F48D78773E64AB8EF29D7EE06061E29360945", "Iot7653", "Iot_7653"),
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC40FC7D31ECDEB29D83EDA9179D950BAD814D5D03BDD", "Iot7652", "BeckettLinkPro_7652"),
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC40FC7935ECDAB69D87E9A11B99950FA98941590BB1D", "Iot7652", "BeckettLinkPro_7652"),
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC40DC5D71CCBEF2FD23AE4A351E38276E26AB1E225DD", "Ofc", "Ofc_7597"),
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC40CC4D51FCAED2AD93EDB9079E66F9819B3B3579EF1", "OfcComms", None),
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC403CBC312D1CB05D416F6D5D135D49274D075BC37E5", "GenisysDcOil", None),
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC402CACD1DC0E538D3429DD2799811B89B51D39970C1", "GenisysDcComms", None),
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC401C9CF00DFD72BCE2AF0C739EFA6A61EA6B92EE1A5", "Aquasmart", None),
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC400C8CD03DED526FD1E173C19527B1895BF3BC39249", "AquasmartComms", None),
]

# Re-encoded LegacyGenisys in bootloader mode
LEGACY_BOOTLOADER_PACKET = "043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CC4488C04D8BDF4CA6F042BEF13D3D703EBCED3D3F6C3B"

# Re-encoded GenisysOil with name key 64, which the product does not define
OIL_UNKNOWN_NAME_PACKET = "043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0606CCC40AC28D45D89560FB42450A5940297843C89F42F7AF"

# Too short to hold the state fields
TRUNCATED_PACKETS = [
    ("043E2D0D011300018E14A88142F50100FF7FBC000000000000000000130201060FFF1A0606CCC40AC2CD05D8D537E8AB", "Genisys75xx", "Genisys_7565"),
    ("043E2E0D011300018E14A88142F50100FF7FBC0000000000000000001402010610FF1A0606CCC40AC2CD05D8D537E8AA5F", "Genisys75xx", "Genisys_7565"),
    ("043E2D0D011300018E14A88142F50100FF7FBC000000000000000000130201060FFF1A0606CCC408C0CD0BD6C519D6F3", "Genisys7505", "Genisys_7505_7575"),
    ("043E2E0D011300018E14A88142F50100FF7FBC0000000000000000001402010610FF1A0606CCC408C0CD0BD6C519D6F211", "Genisys7505", "Genisys_7505_7575"),
    ("043E290D011300018E14A88142F50100FF7FBC0000000000000000000F0201060BFF1A0606CCC40AC2CD05D0", "Genisys75xx", "Genisys_7565"),
    ("043E290D011300018E14A88142F50100FF7FBC0000000000000000000F0201060BFF1A0606CCC408C0CD0BDE", "Genisys7505", "Genisys_7505_7575"),
]

# LegacyGenisys payloads too short to hold the product, name, flag and version
TOO_SHORT_PACKETS = [
    "043E250D011300018E14A88142F50100FF7FBC0000000000000000000B02010607FF1A0606CCC408",
    "043E260D011300018E14A88142F50100FF7FBC0000000000000000000C02010608FF1A0606CCC408C1",
    "043E270D011300018E14A88142F50100FF7FBC0000000000000000000D02010609FF1A0606CCC408C0CC",
    "043E280D011300018E14A88142F50100FF7FBC0000000000000000000E0201060AFF1A0606CCC408C0CD0A",
]

# INPUT_PACKET, cut to 20 and 21 unwrapped bytes: the serial does not fit
SHORT_SERIAL_PACKETS = [
    "043E370D011300018E14A88142F50100FF7FBC0000000000000000001D02010619FF1A0606CCC408C0CD0BDECD2BB3DA6582F160611063413661",
    "043E380D011300018E14A88142F50100FF7FBC0000000000000000001E0201061AFF1A0606CCC408C0CD0BDECD2BB3DA6582F160611063411B4D7D",
]

# Captured from a real Genisys 7565 (MAC replaced): packet, state, cycle count
OIL_CAPTURES = [
    # Standby
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A06A200A4A60EA5B11FA68D1AD3F51516321457711B9F54E18B", "Standby", 10065),
    # RelayTest
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A06DBB469DFB256EEB74182EE31CBF52C28142D0B4B55CEA541", "RelayTest", 10066),
    # Prepurge
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A06EC10FEECEE1FEBC83BE98B2DBA8048C79F47F6ACA79D2095", "Prepurge", 10066),
    # TFI
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A06B24DF9A855F8A35AF1914D83DA4AA2FB49451E4675D55EB3", "TFI", 10066),
    # CarryOver
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A0646F4BC4A8AC5559EC3678DAD348ECC518DEF7072F78B8625", "CarryOver", 10066),
    # Run
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A06C931FACF31E5D237EDAE7E961CBF955BFE928227B077B13E", "Run", 10065),
    # PostPurge
    ("043E390D011300018E14A88142F50100FF7FBC0000000000000000001F0201061BFF1A060FDACB17D8C41ADBF91E3A4107495C04687D07978DDA7989", "PostPurge", 10066),
]

KNOWN_OUTPUT = {
    "firmware": "Beckett",
    "data": True,
    "packet": "no packet id",
    "type": "Genisys7505",
    "burner_product": "Genisys7505",
    "burner_device": "Genisys_7505_7575",
    "burner_serial": 77100,
    "burner_is_bootloader": False,
    "burner_advertisement_version": 1,
    "burner_connectable": True,
    "burner_state": "Standby",
    "burner_last_end_cause": "CFHEnded",
    "burner_cycle_count": 20319,
    "mac": "F54281A8148E",
    "rssi": -68,
    "local_name": "",
}

# GenisysOil shares product key 1 with Genisys75xx, so it is reported as such
OIL_OUTPUT = {
    **KNOWN_OUTPUT,
    "type": "Genisys75xx",
    "burner_product": "Genisys75xx",
    "burner_device": "Genisys_7565",
    "burner_state": "Run",
    "burner_last_end_cause": "FlameLoss",
    "burner_cycle_count": 1234,
}

GAS_OUTPUT = {
    **OIL_OUTPUT,
    "type": "GenisysGas",
    "burner_product": "GenisysGas",
    "burner_device": "Genisys_7595",
}


class TestBeckett:
    """Tests for the Backett parser"""

    def test_beckett(self):
        ble_parser = BleParser()
        # I think actually it is not like this, just padded, but whatever
        # bleak strips off the mfg id -
        hass_mfg_data = unhex(INPUT_PACKET)
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(hass_mfg_data)
        assert sensor_msg
        assert sensor_msg == KNOWN_OUTPUT

    def test_beckett_unknown_product(self, caplog):
        """Unknown product key: no data, no warning (issue #1501)."""
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(
            unhex(UNKNOWN_PRODUCT_PACKET)
        )
        assert sensor_msg is None
        assert tracker_msg is None
        assert not [r for r in caplog.records if r.levelno >= logging.WARNING]

    def test_beckett_unknown_product_report_unknown(self, caplog):
        """Unknown product key with report_unknown logs the advertisement."""
        ble_parser = BleParser(report_unknown="Beckett")
        with caplog.at_level(logging.INFO):
            sensor_msg, tracker_msg = ble_parser.parse_raw_data(
                unhex(UNKNOWN_PRODUCT_PACKET)
            )
        assert sensor_msg is None
        assert tracker_msg is None
        assert [
            r for r in caplog.records
            if r.levelno == logging.INFO and r.getMessage() == UNKNOWN_PRODUCT_LOG
        ]
        assert not [r for r in caplog.records if r.levelno >= logging.WARNING]

    def test_beckett_report_unknown_known_device(self, caplog):
        """report_unknown does not drop the data of a supported device."""
        ble_parser = BleParser(report_unknown="Beckett")
        with caplog.at_level(logging.INFO):
            sensor_msg, tracker_msg = ble_parser.parse_raw_data(
                unhex(INPUT_PACKET)
            )
        assert sensor_msg == KNOWN_OUTPUT
        assert "UNKNOWN Beckett DEVICE" not in caplog.text

    def test_beckett_short_payload(self, caplog):
        """A too short manufacturer record gives no data and no warning."""
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(unhex(SHORT_PACKET))
        assert sensor_msg is None
        assert tracker_msg is None
        assert not [r for r in caplog.records if r.levelno >= logging.WARNING]

    @pytest.mark.parametrize("packet, state, cycle_count", OIL_CAPTURES)
    def test_beckett_genisys_oil(self, packet, state, cycle_count):
        """Captured GenisysOil advertisements in each observed state."""
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(unhex(packet))
        assert sensor_msg == {
            **OIL_OUTPUT,
            "burner_serial": 507,
            "burner_state": state,
            "burner_last_end_cause": "LimitOpen",
            "burner_cycle_count": cycle_count,
        }

    def test_beckett_genisys_oil_bootloader(self):
        """A GenisysOil in bootloader mode reports no burner state."""
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(
            unhex(OIL_BOOTLOADER_PACKET)
        )
        assert sensor_msg == {
            **OIL_OUTPUT,
            "burner_is_bootloader": True,
            "burner_state": "Bootloader",
            "burner_last_end_cause": "Bootloader",
            "burner_cycle_count": None,
        }

    @pytest.mark.parametrize(
        "packet, unknown_field",
        [
            (OIL_UNKNOWN_STATE_PACKET, "burner_state"),
            (OIL_UNKNOWN_END_CAUSE_PACKET, "burner_last_end_cause"),
        ],
    )
    def test_beckett_genisys_oil_unknown_value(self, packet, unknown_field, caplog):
        """An undefined state or end cause is reported as Unknown."""
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(unhex(packet))
        assert sensor_msg == {**OIL_OUTPUT, unknown_field: "Unknown"}
        assert not [r for r in caplog.records if r.levelno >= logging.WARNING]

    def test_beckett_legacy_genisys_unknown_state(self):
        """An undefined LegacyGenisys state is reported as Unknown."""
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(
            unhex(LEGACY_UNKNOWN_STATE_PACKET)
        )
        assert sensor_msg == {**KNOWN_OUTPUT, "burner_state": "Unknown"}

    def test_beckett_genisys_7585(self):
        """GenisysOil name key 1 is the Genisys 7585."""
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(unhex(OIL_7585_PACKET))
        assert sensor_msg == {**OIL_OUTPUT, "burner_device": "Genisys_7585"}

    @pytest.mark.parametrize("packet, state", GAS_PACKETS)
    def test_beckett_genisys_gas(self, packet, state):
        """GenisysGas advertisements include state, end cause and cycles."""
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(unhex(packet))
        assert sensor_msg == {**GAS_OUTPUT, "burner_state": state}

    def test_beckett_genisys_gas_bootloader(self):
        """A GenisysGas in bootloader mode reports no burner state."""
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(
            unhex(GAS_BOOTLOADER_PACKET)
        )
        assert sensor_msg == {
            **GAS_OUTPUT,
            "burner_is_bootloader": True,
            "burner_state": "Bootloader",
            "burner_last_end_cause": "Bootloader",
            "burner_cycle_count": None,
        }

    @pytest.mark.parametrize("packet, product, device", STATELESS_PACKETS)
    def test_beckett_without_state_decoding(self, packet, product, device):
        """Other product keys are identified, without burner state keys."""
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(unhex(packet))
        expected = {
            **KNOWN_OUTPUT,
            "type": product,
            "burner_product": product,
            "burner_device": device,
        }
        del expected["burner_state"]
        del expected["burner_last_end_cause"]
        del expected["burner_cycle_count"]
        if device is None:
            del expected["burner_device"]
        assert sensor_msg == expected

    def test_beckett_legacy_genisys_bootloader(self):
        """A LegacyGenisys in bootloader mode reports no made up values."""
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(
            unhex(LEGACY_BOOTLOADER_PACKET)
        )
        assert sensor_msg == {
            **KNOWN_OUTPUT,
            "burner_is_bootloader": True,
            "burner_state": "Bootloader",
            "burner_last_end_cause": "Bootloader",
            "burner_cycle_count": None,
            "burner_serial": sensor_msg["burner_serial"],
        }

    def test_beckett_unknown_device_name(self):
        """An undefined name key only empties the device name."""
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(
            unhex(OIL_UNKNOWN_NAME_PACKET)
        )
        expected = {**OIL_OUTPUT, "burner_serial": sensor_msg["burner_serial"]}
        del expected["burner_device"]
        assert sensor_msg == expected

    @pytest.mark.parametrize("packet, product, device", TRUNCATED_PACKETS)
    def test_beckett_truncated_state(self, packet, product, device):
        """A payload without the state fields does not invent values."""
        ble_parser = BleParser()
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(unhex(packet))
        assert sensor_msg["burner_product"] == product
        assert sensor_msg["burner_device"] == device
        assert sensor_msg["burner_state"] is None
        assert sensor_msg["burner_last_end_cause"] is None
        assert sensor_msg["burner_cycle_count"] is None

    @pytest.mark.parametrize(
        "packet",
        [
            OIL_UNKNOWN_STATE_PACKET,
            OIL_UNKNOWN_END_CAUSE_PACKET,
            OIL_UNKNOWN_NAME_PACKET,
            LEGACY_UNKNOWN_STATE_PACKET,
        ],
    )
    def test_beckett_unknown_value_report_unknown(self, packet, caplog):
        """report_unknown logs the advertisement and keeps the data."""
        ble_parser = BleParser(report_unknown="Beckett")
        with caplog.at_level(logging.INFO):
            sensor_msg, tracker_msg = ble_parser.parse_raw_data(unhex(packet))
        assert sensor_msg
        assert "UNKNOWN Beckett DEVICE" in caplog.text

    def test_beckett_product_key_zero(self, caplog):
        """Product key 0 is an unknown device, and is logged as such."""
        ble_parser = BleParser(report_unknown="Beckett")
        with caplog.at_level(logging.INFO):
            sensor_msg, tracker_msg = ble_parser.parse_raw_data(
                unhex(PRODUCT_KEY_ZERO_PACKET)
            )
        assert sensor_msg is None
        assert tracker_msg is None
        assert "UNKNOWN Beckett DEVICE" in caplog.text


@pytest.mark.parametrize(
    "key, value",
    [("burner_state", "Run"), ("burner_last_end_cause", "FlameLoss"), ("burner_cycle_count", 20320)],
)
def test_beckett_sensor_attributes_follow_changes(key, value):
    """Attributes are updated while the value of the sensor stays the same."""
    config = {"use_median": False, "restore_state": False, CONF_DEVICES: []}
    description = next(desc for desc in SENSOR_TYPES if desc.key == "burner_product")
    sensor = OilBurnerStateSensor(config, "F54281A8148E", "Genisys7505", "Beckett", description)
    sensor.collect(dict(KNOWN_OUTPUT), 1)
    sensor.pending_update = False

    sensor.collect(dict(KNOWN_OUTPUT), 1)
    assert sensor.pending_update is False

    sensor.collect({**KNOWN_OUTPUT, key: value}, 1)
    assert sensor.pending_update is True
    assert sensor.extra_state_attributes[key] == value


@pytest.mark.parametrize("packet", TOO_SHORT_PACKETS)
def test_beckett_too_short_for_header(packet, caplog):
    """A payload without the header fields is not a device."""
    ble_parser = BleParser(report_unknown="Beckett")
    with caplog.at_level(logging.INFO):
        sensor_msg, tracker_msg = ble_parser.parse_raw_data(unhex(packet))
    assert sensor_msg is None
    assert "UNKNOWN Beckett DEVICE" in caplog.text


async def test_beckett_sensors_without_new_values():
    """A bootloader report updates every attribute and keeps the cycle count."""
    queue = asyncio.Queue()
    for packet in (INPUT_PACKET, LEGACY_BOOTLOADER_PACKET):
        queue.put_nowait(BleParser().parse_raw_data(unhex(packet))[0])
    queue.put_nowait(None)
    source = SimpleNamespace(async_q=queue)
    config = {
        "period": 60, CONF_DEVICES: [], "use_median": False,
        "restore_state": False, "log_spikes": False,
    }
    monitor = SimpleNamespace(dataqueue={"measuring": source}, config=config)
    entities = []
    await BLEupdater(monitor, entities.extend, "entry_id").async_run(None)
    sensors = {entity.entity_description.key: entity for entity in entities}

    assert sensors["burner_cycle_count"].native_value == 20319
    assert sensors["burner_state"].native_value == "Bootloader"
    for key in ("burner_serial", "burner_state", "burner_cycle_count"):
        attributes = sensors[key].extra_state_attributes
        assert attributes["burner_state"] == "Bootloader"
        assert attributes["burner_last_end_cause"] == "Bootloader"
        assert attributes["burner_cycle_count"] == 20319


@pytest.mark.parametrize("packet", SHORT_SERIAL_PACKETS)
def test_beckett_too_short_for_serial(packet):
    """The trailing flag and version are not read as part of the serial."""
    sensor_msg, tracker_msg = BleParser().parse_raw_data(unhex(packet))
    assert sensor_msg == {**KNOWN_OUTPUT, "burner_serial": None}
