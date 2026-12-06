"""Config flow tests with a mocked njsPC."""

import aiohttp
from ipaddress import IPv4Address

from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.data_entry_flow import FlowResultType

from custom_components.njspc_ha.config_flow import ZeroconfServiceInfo
from custom_components.njspc_ha.const import DOMAIN, USE_SSL


async def test_user_flow_https(hass, aioclient_mock):
    """An https URL is stored as TLS and probed with that scheme."""
    aioclient_mock.get(
        "https://pool.example:443/state/all",
        json={"model": "IntelliCenter"},
    )
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_HOST: "https://pool.example", CONF_PORT: 443, USE_SSL: False},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_HOST] == "pool.example"
    assert result["data"][CONF_PORT] == 443
    assert result["data"][USE_SSL] is True


async def test_user_flow_cannot_connect(hass, aioclient_mock):
    aioclient_mock.get(
        "http://192.0.2.10:4200/state/all",
        exc=aiohttp.ClientError("connection refused"),
    )
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_HOST: "192.0.2.10", CONF_PORT: 4200, USE_SSL: False},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"]["base"] == "cannot_connect"


async def test_user_flow_already_configured(hass, aioclient_mock):
    aioclient_mock.get(
        "http://192.168.1.50:4200/state/all",
        json={"model": "IntelliCenter"},
    )
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: "192.168.1.50", CONF_PORT: 4200, USE_SSL: False},
        unique_id="njspcha_1921681504200",
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_HOST: "192.168.1.50", CONF_PORT: 4200, USE_SSL: False},
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_zeroconf_discovery_shows_confirm(hass):
    """Discovery must not raise when matching existing entries."""
    discovery = ZeroconfServiceInfo(
        ip_address=IPv4Address("192.168.1.50"),
        ip_addresses=[IPv4Address("192.168.1.50")],
        port=4200,
        hostname="njspc.local.",
        type="_poolcontroller._tcp.local.",
        name="njsPC._poolcontroller._tcp.local.",
        properties={},
    )
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "zeroconf"}, data=discovery
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "zeroconf_confirm"
