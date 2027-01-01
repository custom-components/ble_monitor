"""The tests for the Aranet ble_parser."""
import pytest
from ble_monitor.ble_parser import BleParser


def parse(data):
    """Parse an advertisement of an Aranet2."""
    payload = bytes.fromhex("0201061bff0207" + data)
    report = b"\x02\x01\x00\x01" + bytes.fromhex("f8782600aac0") + bytes([len(payload)]) + payload + b"\xc4"
    return BleParser().parse_raw_data(bytes([0x04, 0x3E, len(report)]) + report)[0]


@pytest.mark.parametrize("temp, temperature", [("9901", 20.45), ("ecff", -1.0), ("0040", None)])
def test_aranet2(temp, temperature):
    """Test Aranet parser for Aranet2."""
    sensor_msg = parse(f"01210404010000000000{temp}00000a02003b097800520064")

    assert sensor_msg["firmware"] == "Aranet"
    assert sensor_msg["type"] == "Aranet2"
    assert sensor_msg["mac"] == "C0AA002678F8"
    assert sensor_msg["packet"] == 100
    assert sensor_msg["data"]
    assert sensor_msg.get("temperature") == temperature
    assert sensor_msg["humidity"] == 52.2
    assert sensor_msg["battery"] == 59
    assert sensor_msg["rssi"] == -60


def test_aranet2_integrations_disabled():
    """Test that data is ignored if Smart Home integrations is not enabled."""
    assert parse("01010404010000000000990100000a02003b007800520064") is None
