"""Config flow for njsPC-HA integration."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import ConfigFlowResult
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import AbortFlow
from homeassistant.exceptions import HomeAssistantError
import aiohttp

from homeassistant.helpers import aiohttp_client

# Home Assistant 2025.1 still exports these from the components. 2026.2 moved
# them to helpers.service_info so the config flow does not import zeroconf.
try:
    from homeassistant.helpers.service_info.ssdp import SsdpServiceInfo
    from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
except ImportError:  # pragma: no cover - exercised on the 2025.1 test harness
    from homeassistant.components.ssdp import SsdpServiceInfo
    from homeassistant.components.zeroconf import ZeroconfServiceInfo
from urllib.parse import urlparse


from homeassistant.const import CONF_HOST, CONF_PORT

from .const import DOMAIN, USE_SSL
from .util import base_url, parse_host_input

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_PORT, default=4200): int,
        vol.Optional(USE_SSL, default=False): bool,
    }
)


async def validate_input(hass: HomeAssistant, data: dict[str, Any]) -> dict[str, Any]:
    """Validate the user input allows us to connect.

    Data has the keys from STEP_USER_DATA_SCHEMA with values provided by the user.
    The host field may be a bare address or an http(s) URL. The resolved
    host, port, and use_ssl flag are written back onto ``data``.
    """
    parsed = parse_host_input(
        data[CONF_HOST],
        data[CONF_PORT],
        use_ssl=bool(data.get(USE_SSL)),
    )
    data.update(parsed)

    session = aiohttp_client.async_get_clientsession(hass)
    url = f"{base_url(data)}/state/all"
    try:
        async with session.get(url) as resp:
            if resp.status != 200:
                raise CannotConnect
    except aiohttp.ClientError as err:
        raise CannotConnect from err

    return {"title": f"njsPC ({data[CONF_HOST]})"}


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for njsPC-HA."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize."""
        self.zero_conf = None
        self.host = None
        self.port = None
        self.use_ssl = False
        self.server_id = None
        self.controller_name = None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        if user_input is None:
            return self.async_show_form(
                step_id="user", data_schema=STEP_USER_DATA_SCHEMA
            )

        errors = {}

        try:
            info = await validate_input(self.hass, user_input)
            self.server_id = (
                f'njspcha_{user_input[CONF_HOST].replace(".", "")}{user_input[CONF_PORT]}'
            )
            await self.async_set_unique_id(self.server_id)
            self._abort_if_unique_id_configured()
        except AbortFlow:
            raise
        except CannotConnect:
            errors["base"] = "cannot_connect"
        except Exception:  # pylint: disable=broad-except
            _LOGGER.exception("Unexpected exception")
            errors["base"] = "unknown"
        else:
            return self.async_create_entry(title=info["title"], data=user_input)

        return self.async_show_form(
            step_id="user", data_schema=STEP_USER_DATA_SCHEMA, errors=errors
        )

    async def async_step_zeroconf(
        self, discovery_info: ZeroconfServiceInfo
    ) -> ConfigFlowResult:
        """Handle zeroconf discovery."""
        self.zero_conf = discovery_info
        # ip_address is the address HA says is safe to connect to. host is
        # that same address as a string on current cores.
        host = str(getattr(discovery_info, "ip_address", None) or discovery_info.host)
        port = discovery_info.port or 4200
        self.server_id = f'njspcha_{host.replace(".", "")}{port}'
        # Match config-entry data. Passing the unique-id string here raises
        # because the helper expects a dict of entry data.
        self._async_abort_entries_match({CONF_HOST: host, CONF_PORT: port})

        # Check if already configured
        await self.async_set_unique_id(self.server_id)
        self._abort_if_unique_id_configured()
        self.context.update(
            {
                "title_placeholders": {
                    CONF_HOST: discovery_info.host,
                    CONF_PORT: discovery_info.port,
                },
            }
        )
        return await self.async_step_zeroconf_confirm()

    async def async_step_zeroconf_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle a flow initiated by zeroconf."""
        if user_input is not None:
            host = str(
                getattr(self.zero_conf, "ip_address", None) or self.zero_conf.host
            )
            data = {
                CONF_HOST: host,
                CONF_PORT: self.zero_conf.port or 4200,
                USE_SSL: False,
            }
            return self.async_create_entry(title=f"njsPC ({host})", data=data)
        return self.async_show_form(
            step_id="zeroconf_confirm",
            data_schema=vol.Schema({}),
            description_placeholders={
                CONF_HOST: self.zero_conf.host,
                CONF_PORT: self.zero_conf.port,
            },
        )

    async def async_step_ssdp(self, discovery_info: SsdpServiceInfo) -> ConfigFlowResult:
        """Handle a flow initialized by SSDP discovery."""
        parsed = urlparse(discovery_info.ssdp_location or "")
        self.host = parsed.hostname
        self.port = parsed.port or 4200
        self.use_ssl = parsed.scheme == "https"
        if not self.host:
            return self.async_abort(reason="cannot_connect")
        self.server_id = f'njspcha_{self.host.replace(".", "")}{self.port}'
        await self.async_set_unique_id(self.server_id)
        self._abort_if_unique_id_configured()
        self.controller_name = discovery_info.upnp.get(
            "friendlyName", self.host
        )
        self.context.update(
            {
                "title_placeholders": {
                    "name": self.controller_name,
                    CONF_HOST: self.host,
                    CONF_PORT: self.port,
                },
            }
        )
        return await self.async_step_ssdp_confirm()

    async def async_step_ssdp_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle a flow initiated by zeroconf."""
        if user_input is not None:
            data = {
                CONF_HOST: self.host,
                CONF_PORT: self.port,
                USE_SSL: self.use_ssl,
            }
            return self.async_create_entry(title=f"njsPC ({self.host})", data=data)
        return self.async_show_form(
            step_id="ssdp_confirm",
            data_schema=vol.Schema({}),
            description_placeholders={
                "name": self.controller_name,
                CONF_HOST: self.host,
                CONF_PORT: self.port,
            },
        )


class CannotConnect(HomeAssistantError):
    """Error to indicate we cannot connect."""
