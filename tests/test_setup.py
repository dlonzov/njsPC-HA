"""Integration setup against a mocked njsPC /state/all payload."""

from homeassistant.components.climate import (
    ATTR_CURRENT_TEMPERATURE,
    ATTR_HVAC_MODE,
    ATTR_TEMPERATURE,
    DOMAIN as CLIMATE_DOMAIN,
    HVACMode,
    ClimateEntity,
)
from homeassistant.const import ATTR_ENTITY_ID, CONF_HOST, CONF_PORT
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.njspc_ha.bodies import BodyHeater
from custom_components.njspc_ha.const import DOMAIN, USE_SSL
from tests.njspc_fixture import BASE, HOST, PORT, install_mocks

from homeassistant.components.light import ATTR_BRIGHTNESS
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM


async def _setup(hass, aioclient_mock):
    # The fixture temperatures are Fahrenheit. The test hass defaults to Celsius,
    # and climate converts the device unit into the configured unit system.
    hass.config.units = US_CUSTOMARY_SYSTEM
    install_mocks(aioclient_mock)
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: HOST, CONF_PORT: PORT, USE_SSL: False},
        unique_id="njspcha_1921681504200",
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _unique(hass, suffix: str):
    registry = er.async_get(hass)
    matches = [
        entry
        for entry in registry.entities.values()
        if entry.unique_id and entry.unique_id.endswith(suffix)
    ]
    assert matches, f"no entity unique id ending with {suffix}"
    return matches[0]


def test_climate_properties_match_this_core():
    """2026.11 reads native_*; the 2025.1 harness reads the previous names.

    Defining the deprecated name on 2026.11 is the warning that stops
    working in 2027.11. Only the names this core actually reads are set.
    """
    modern = hasattr(ClimateEntity, "native_temperature_unit")
    native_names = (
        "native_temperature_unit",
        "native_current_temperature",
        "native_target_temperature",
        "native_target_temperature_high",
        "native_target_temperature_low",
    )
    legacy_names = (
        "temperature_unit",
        "current_temperature",
        "target_temperature",
        "target_temperature_high",
        "target_temperature_low",
    )
    present = native_names if modern else legacy_names
    absent = legacy_names if modern else native_names
    for name in present:
        assert name in BodyHeater.__dict__
    for name in absent:
        assert name not in BodyHeater.__dict__


async def test_setup_creates_heater_pump_dimmer_and_salt(hass, aioclient_mock):
    await _setup(hass, aioclient_mock)

    climate = hass.states.get("climate.pool_heater")
    assert climate is not None
    assert climate.state == HVACMode.HEAT
    assert climate.attributes[ATTR_CURRENT_TEMPERATURE] == 78
    assert climate.attributes[ATTR_TEMPERATURE] == 84

    running = hass.states.get("binary_sensor.filter_pump_running_state")
    assert running is not None
    assert running.state == "on"

    speed = hass.states.get("sensor.filter_pump_speed")
    assert speed is not None
    assert speed.attributes["max_speed"] == 3450
    assert not isinstance(speed.attributes["max_speed"], tuple)

    dimmer = hass.states.get("light.dimmer")
    assert dimmer is not None
    assert dimmer.attributes["brightness"] == round(40 * 255 / 100)
    assert "switch.dimmer" not in hass.states.async_entity_ids()

    salt = _unique(hass, "_chlorinator_1_saltlevel")
    assert hass.states.get(salt.entity_id) is not None
    remaining = _unique(hass, "_chlorinator_1_superchlor_remaining")
    assert hass.states.get(remaining.entity_id).state == "120"

    device_reg = dr.async_get(hass)
    pump_device = device_reg.async_get_device(
        identifiers={(DOMAIN, "1921681504200", "pump", 1)}
    )
    assert pump_device is not None
    assert pump_device.name == "Filter Pump"


async def test_set_temperature_sends_both_setpoint_keys(hass, aioclient_mock):
    await _setup(hass, aioclient_mock)
    await hass.services.async_call(
        CLIMATE_DOMAIN,
        "set_temperature",
        {ATTR_ENTITY_ID: "climate.pool_heater", ATTR_TEMPERATURE: 86},
        blocking=True,
    )
    puts = [call for call in aioclient_mock.mock_calls if call[0] == "PUT"]
    assert puts
    body = puts[-1][2]
    assert body["heatSetpoint"] == 86
    assert body["setPoint"] == 86
    assert str(puts[-1][1]) == f"{BASE}/state/body/setPoint"


async def test_dimmer_brightness_calls_set_dimmer_level(hass, aioclient_mock):
    await _setup(hass, aioclient_mock)
    await hass.services.async_call(
        "light",
        "turn_on",
        {ATTR_ENTITY_ID: "light.dimmer", ATTR_BRIGHTNESS: 255},
        blocking=True,
    )
    puts = [
        call
        for call in aioclient_mock.mock_calls
        if call[0] == "PUT" and str(call[1]).endswith("setDimmerLevel")
    ]
    assert puts
    assert puts[-1][2] == {"id": 3, "level": 100}


async def test_pump_partial_update_keeps_running_state(hass, aioclient_mock):
    entry = await _setup(hass, aioclient_mock)
    coordinator = hass.data[DOMAIN][entry.entry_id]
    coordinator.async_set_updated_data({"event": "pump", "id": 1, "command": 4})
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.filter_pump_running_state").state == "on"

    coordinator.async_set_updated_data(
        {"event": "pump", "id": 1, "command": 4, "rpm": 0, "watts": 0, "flow": 0}
    )
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.filter_pump_running_state").state == "off"
