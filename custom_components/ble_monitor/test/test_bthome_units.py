"""Tests for the units of BTHome measurements that differ from the default unit of the sensor."""
import pytest
from ble_monitor.ble_parser import BleParser
from ble_monitor.const import SENSOR_TYPES
from ble_monitor.sensor import AccelerationSensor, PowerSensor, WeightSensor
from homeassistant.const import CONF_DEVICES

MAC = "54:48:E6:8F:80:A5"


# The payloads and values are the examples of https://bthome.io/format
@pytest.mark.parametrize("sensor_class, key, data_string, value, unit", [
    (PowerSensor, "power", "043E1802010000A5808FE648540C0201060816D2FC400B021B00CC", 69.14, "W"),
    (AccelerationSensor, "acceleration", "043E1702010000A5808FE648540B0201060716D2FC40518756CC", 22.151, "m/s²"),
    (WeightSensor, "weight", "043E1702010000A5808FE648540B0201060716D2FC40073E1DCC", 74.86, "lbs"),
    (WeightSensor, "weight", "043E1702010000A5808FE648540B0201060716D2FC40065E1FCC", 80.3, "kg"),
])
def test_bthome_unit(sensor_class, key, data_string, value, unit):
    """The sensor shows the unit in which BTHome sends the measurement."""
    sensor_msg, _ = BleParser().parse_raw_data(bytes.fromhex(data_string))
    config = {"use_median": False, "restore_state": False, CONF_DEVICES: []}
    description = next(desc for desc in SENSOR_TYPES if desc.key == key)
    sensor = sensor_class(config, MAC, "BTHome", "BTHome V2", description)

    sensor.collect(sensor_msg, 1)

    assert sensor.native_value == value
    assert sensor.native_unit_of_measurement == unit


def test_default_acceleration_unit():
    """Other devices still report the acceleration in mG."""
    config = {"use_median": False, "restore_state": False, CONF_DEVICES: []}
    description = next(desc for desc in SENSOR_TYPES if desc.key == "acceleration")
    sensor = AccelerationSensor(config, MAC, "Ruuvitag", "Ruuvitag V5", description)

    sensor.collect({"acceleration": 1044.9, "type": "Ruuvitag", "packet": 1, "firmware": "Ruuvitag V5", "mac": MAC}, 1)

    assert sensor.native_unit_of_measurement == "mG"
