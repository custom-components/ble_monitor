"""Tests for the reset timer of button, dimmer, switch and remote sensors."""
from datetime import timedelta

import pytest
from ble_monitor.const import DOMAIN, SENSOR_TYPES
from ble_monitor.sensor import (BaseRemoteSensor, ButtonSensor, DimmerSensor,
                                SwitchSensor)
from homeassistant.const import CONF_DEVICES
from homeassistant.helpers import entity_registry
from pytest_homeassistant.common import (MockEntityPlatform,
                                         async_fire_time_changed)

MAC = "A4:C1:38:01:02:03"
SENSORS = [
    (ButtonSensor, "button", {"button": "single press"}, "single press"),
    (DimmerSensor, "dimmer", {"dimmer": "rotate right", "steps": 2}, "rotate right 2 steps"),
    (SwitchSensor, "one btn switch", {"one btn switch": "toggle", "button switch": "single press"}, "single press"),
    (BaseRemoteSensor, "remote", {"remote": "on", "button": "single press"}, "single press on"),
]


async def add_sensor(hass, sensor_class, key, reset_timer):
    """Add a sensor to Home Assistant."""
    config = {
        "use_median": False,
        "restore_state": False,
        CONF_DEVICES: [{"mac": MAC, "reset_timer": reset_timer}],
    }
    description = next(desc for desc in SENSOR_TYPES if desc.key == key)
    sensor = sensor_class(config, MAC, "test", "test", description)
    await MockEntityPlatform(hass, domain="sensor", platform_name=DOMAIN).async_add_entities([sensor])
    return sensor


async def press(hass, sensor, data):
    """Handle a press in the same way as the updater."""
    sensor.collect({**data, "packet": 1, "firmware": "test", "mac": MAC}, 1)
    sensor.async_schedule_update_ha_state(True)
    await hass.async_block_till_done()


async def wait(hass, freezer, seconds):
    """Move the time forward."""
    freezer.tick(timedelta(seconds=seconds))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


@pytest.mark.parametrize("sensor_class, key, data, pressed", SENSORS)
async def test_press_restarts_reset_timer(hass, freezer, sensor_class, key, data, pressed):
    """A new press restarts the countdown."""
    sensor = await add_sensor(hass, sensor_class, key, 35)

    await press(hass, sensor, data)
    await wait(hass, freezer, 30)
    await press(hass, sensor, data)
    await wait(hass, freezer, 10)
    assert hass.states.get(sensor.entity_id).state == pressed

    await wait(hass, freezer, 30)
    assert hass.states.get(sensor.entity_id).state == "no press"


@pytest.mark.parametrize("sensor_class, key, data, pressed", SENSORS)
async def test_single_press_is_reset(hass, freezer, sensor_class, key, data, pressed):
    """A single press is reset, also when an earlier press was already reset."""
    sensor = await add_sensor(hass, sensor_class, key, 35)

    for _ in range(2):
        await press(hass, sensor, data)
        await wait(hass, freezer, 30)
        assert hass.states.get(sensor.entity_id).state == pressed
        await wait(hass, freezer, 10)
        assert hass.states.get(sensor.entity_id).state == "no press"


@pytest.mark.parametrize("sensor_class, key, data, pressed", SENSORS)
async def test_reset_timer_disabled(hass, freezer, sensor_class, key, data, pressed):
    """A press is kept when the reset timer is 0."""
    sensor = await add_sensor(hass, sensor_class, key, 0)

    await press(hass, sensor, data)
    await wait(hass, freezer, 3600)
    assert hass.states.get(sensor.entity_id).state == pressed


@pytest.mark.parametrize("sensor_class, key, data, pressed", SENSORS)
async def test_reset_timer_is_cancelled_on_removal(hass, freezer, sensor_class, key, data, pressed):
    """A removed sensor is not reset anymore."""
    sensor = await add_sensor(hass, sensor_class, key, 35)

    await press(hass, sensor, data)
    await sensor.async_remove()
    await wait(hass, freezer, 40)
    assert sensor.native_value == pressed


@pytest.mark.parametrize("sensor_class, key, data, pressed", SENSORS)
async def test_refresh_does_not_restart_reset_timer(hass, freezer, sensor_class, key, data, pressed):
    """A refresh without a new press doesn't restart the countdown."""
    sensor = await add_sensor(hass, sensor_class, key, 35)

    await press(hass, sensor, data)
    await wait(hass, freezer, 30)
    await sensor.async_update_ha_state(True)
    assert hass.states.get(sensor.entity_id).state == pressed
    await wait(hass, freezer, 10)
    assert hass.states.get(sensor.entity_id).state == "no press"


@pytest.mark.parametrize("sensor_class, key, data, pressed", SENSORS)
async def test_renamed_sensor_is_reset(hass, freezer, sensor_class, key, data, pressed):
    """A press is still reset in time when the entity id is changed."""
    sensor = await add_sensor(hass, sensor_class, key, 35)

    await press(hass, sensor, data)
    await wait(hass, freezer, 20)
    entity_registry.async_get(hass).async_update_entity(sensor.entity_id, new_entity_id="sensor.renamed")
    await wait(hass, freezer, 10)
    assert hass.states.get("sensor.renamed").state == pressed
    await wait(hass, freezer, 10)
    assert hass.states.get("sensor.renamed").state == "no press"
