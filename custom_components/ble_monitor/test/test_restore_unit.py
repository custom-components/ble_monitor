"""Tests for restoring the unit of measurement."""
import pytest
from ble_monitor.const import DOMAIN, SENSOR_TYPES
from ble_monitor.sensor import MeasuringSensor, WeightSensor
from homeassistant.const import CONF_DEVICES
from homeassistant.core import State
from homeassistant.helpers import entity_registry
from pytest_homeassistant.common import (MockEntityPlatform,
                                         mock_restore_cache_with_extra_data)

MAC = "A4:C1:38:01:02:03"
ENTITY_ID = "sensor.test"


@pytest.mark.parametrize("sensor_class, key, restored_unit, expected_unit", [
    (MeasuringSensor, "voltage", None, "V"),
    (MeasuringSensor, "voltage", "V", "V"),
    (WeightSensor, "weight", None, "kg"),
    (WeightSensor, "weight", "lb", "lb"),
])
async def test_restore_unit(hass, sensor_class, key, restored_unit, expected_unit):
    """The default unit is used if the old state has no unit."""
    mock_restore_cache_with_extra_data(hass, [(
        State(ENTITY_ID, "3.0"),
        {"native_value": 3.0, "native_unit_of_measurement": restored_unit},
    )])
    config = {"use_median": False, "restore_state": True, CONF_DEVICES: []}
    description = next(desc for desc in SENSOR_TYPES if desc.key == key)
    sensor = sensor_class(config, MAC, "test", "test", description)
    entity_registry.async_get(hass).async_get_or_create(
        "sensor", DOMAIN, sensor.unique_id, suggested_object_id="test"
    )
    await MockEntityPlatform(hass, domain="sensor", platform_name=DOMAIN).async_add_entities([sensor])

    state = hass.states.get(ENTITY_ID)
    assert state.state == "3.0"
    assert state.attributes["unit_of_measurement"] == expected_unit
