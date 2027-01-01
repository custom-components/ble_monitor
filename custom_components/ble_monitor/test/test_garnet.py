"""The tests for the Garnet ble_parser."""
from ble_monitor.ble_parser import BleParser


def test_garnet_709_btp7():
    """Test Garnet parser for SeeLevel II 709-BTP7."""
    payload = bytes.fromhex("02010603033b1811ffc00cd00200420b66080c6e6e6e7b0000") + b"\x05\x09G709"
    report = b"\x02\x01\x00\x00" + bytes.fromhex("7a44fada3bd8") + bytes([len(payload)]) + payload + b"\xd8"
    sensor_msg, _ = BleParser().parse_raw_data(bytes([0x04, 0x3E, len(report)]) + report)

    assert sensor_msg == {
        "firmware": "Garnet",
        "type": "SeeLevel II 709-BTP7",
        "mac": "D83BDAFA447A",
        "packet": "no packet id",
        "data": True,
        "fresh tank": 66,
        "grey tank": 11,
        "fresh tank 2": 8,
        "grey tank 2": 12,
        "voltage": 12.3,
        "rssi": -40,
        "local_name": "G709",
    }
