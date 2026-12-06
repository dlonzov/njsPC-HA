"""Unit tests for njsPC payload helpers."""

from custom_components.njspc_ha.util import (
    base_url,
    parse_host_input,
    pump_is_running,
    temperature_unit,
)
from homeassistant.const import CONF_HOST, CONF_PORT, UnitOfTemperature

from custom_components.njspc_ha.const import USE_SSL


def test_parse_https_url_selects_tls_and_port():
    parsed = parse_host_input("https://pool.example:4443/state/all", 4200, False)
    assert parsed[CONF_HOST] == "pool.example"
    assert parsed[CONF_PORT] == 4443
    assert parsed[USE_SSL] is True
    assert base_url(parsed) == "https://pool.example:4443"


def test_bare_host_stays_http():
    parsed = parse_host_input("192.168.1.50", 4200, False)
    assert base_url(parsed) == "http://192.168.1.50:4200"


def test_missing_use_ssl_key_is_http():
    assert base_url({CONF_HOST: "10.0.0.5", CONF_PORT: 4200}) == "http://10.0.0.5:4200"


def test_celsius_from_name_when_val_is_missing():
    assert temperature_unit({"name": "C"}) == UnitOfTemperature.CELSIUS
    assert temperature_unit({"val": 0, "name": "F"}) == UnitOfTemperature.FAHRENHEIT


def test_relay_pump_uses_relay_bit():
    assert pump_is_running({"relay": 1}) is True
    assert pump_is_running({"relay": 0}) is False


def test_regal_modbus_command_is_not_the_run_flag():
    """command 4 with rpm means running. command 4 alone does not."""
    assert pump_is_running({"command": 4, "rpm": 3450, "watts": 1406}) is True
    assert pump_is_running({"command": 4, "rpm": 0, "watts": 0}) is False
    assert pump_is_running({"command": 10}) is None


def test_command_only_payload_does_not_decide():
    assert pump_is_running({"command": 10, "id": 1}) is None
