"""Shared helpers for the njsPC-HA integration."""

from __future__ import annotations

from typing import Any

from homeassistant.const import CONF_HOST, CONF_PORT, UnitOfTemperature

from .const import FLOW, RPM, USE_SSL, WATTS

# njsPC reports dimmer circuits as type name "dimmer" (IntelliCenter circuit type 8).
DIMMER_TYPE_VALUE = 8


def section(config: dict[str, Any] | None, key: str) -> list:
    """Return a list section from state/all, or an empty list when it is absent.

    A partial snapshot used to raise KeyError and take down the whole platform.
    """
    if not config:
        return []
    value = config.get(key)
    if isinstance(value, list):
        return value
    return []


def parse_host_input(raw_host: str, port: int, use_ssl: bool = False) -> dict[str, Any]:
    """Normalize a host from the config flow.

    A pasted URL may include a scheme and a port. An https scheme or the
    use_ssl flag selects TLS. The stored host is only the hostname or IP so
    the runtime URL is built in one place.
    """
    text = (raw_host or "").strip()
    lowered = text.lower()
    if lowered.startswith("https://"):
        use_ssl = True
        text = text[8:]
    elif lowered.startswith("http://"):
        text = text[7:]
    text = text.split("/")[0].strip()

    host = text
    if host.startswith("[") and "]" in host:
        end = host.find("]")
        suffix = host[end + 1 :]
        host = host[1:end]
        if suffix.startswith(":") and suffix[1:].isdigit():
            port = int(suffix[1:])
    elif host.count(":") == 1:
        host_part, port_part = host.rsplit(":", 1)
        if port_part.isdigit():
            host = host_part
            port = int(port_part)

    return {
        CONF_HOST: host.lower(),
        CONF_PORT: int(port),
        USE_SSL: bool(use_ssl),
    }


def base_url(data: dict[str, Any]) -> str:
    """Return the njsPC origin for a config entry.

    Entries created before TLS support have no use_ssl key and stay on http.
    """
    scheme = "https" if data.get(USE_SSL) else "http"
    return f"{scheme}://{data[CONF_HOST]}:{data[CONF_PORT]}"


def units_are_celsius(units: Any) -> bool:
    """Return whether an njsPC temps.units payload is Celsius.

    IntelliCenter and Nixie send ``{val, name, desc}``. val 0 is Fahrenheit.
    Some snapshots only include the name.
    """
    if isinstance(units, dict):
        name = str(units.get("name", "")).strip().lower()
        if name in {"c", "celsius"}:
            return True
        if name in {"f", "fahrenheit"}:
            return False
        return units.get("val") == 1
    if isinstance(units, str):
        return units.strip().lower() in {"c", "celsius"}
    return units == 1


def temperature_unit(units: Any) -> str:
    """Map an njsPC temperature-unit payload to a Home Assistant unit."""
    if units_are_celsius(units):
        return UnitOfTemperature.CELSIUS
    return UnitOfTemperature.FAHRENHEIT


def pump_is_running(data: dict[str, Any] | None) -> bool | None:
    """Return whether a pump is moving water.

    ``None`` means this payload has no running-state fields, so the caller
    keeps the previous value. Positive rpm, watts, or flow means the pump is
    running. That covers IntelliFlo (often command 10) and Regal Modbus pumps
    (command 4 while rpm and watts are already non-zero). A relay bitmask is
    the signal for relay and SuperFlo pumps that do not report rpm.
    ``command == 10`` is not treated as running.
    """
    if not data:
        return None

    saw_measurement = False
    for key in (RPM, WATTS, FLOW):
        if key not in data or data[key] is None:
            continue
        saw_measurement = True
        try:
            if float(data[key]) > 0:
                return True
        except (TypeError, ValueError):
            continue

    if "relay" in data and data["relay"] is not None:
        try:
            return float(data["relay"]) > 0
        except (TypeError, ValueError):
            return False

    if saw_measurement:
        return False
    return None


def entity_unique_id(
    controller_id: str, equipment_class: str, equipment_id: Any, suffix: str
) -> str:
    """Build a stable entity unique id.

    ``controller_id`` stays the host/port key already stored on the config
    entry. Swapping it for an njsPC equipment uuid would orphan every entity
    an existing installation has registered.
    """
    return f"{controller_id}_{equipment_class}_{equipment_id}_{suffix}"


def is_dimmer_circuit(circuit: dict[str, Any]) -> bool:
    """Return whether a circuit is an njsPC dimmer."""
    type_info = circuit.get("type") or {}
    if str(type_info.get("name", "")).lower() == "dimmer":
        return True
    return type_info.get("val") == DIMMER_TYPE_VALUE


def chlorinator_is_present(chlorinator: dict[str, Any]) -> bool:
    """Return whether a chlorinator object is real equipment.

    state/all includes placeholder chlorinators with type ``none``. Salt,
    output, and status fields are sometimes absent until the cell reports,
    so callers should still create entities for a real cell.
    """
    if "id" not in chlorinator:
        return False
    type_info = chlorinator.get("type") or {}
    return str(type_info.get("name", "")).lower() != "none"


def level_to_brightness(level: int) -> int:
    """Map an njsPC dimmer level (0-100) to a Home Assistant brightness (0-255)."""
    return max(0, min(255, round(int(level) * 255 / 100)))


def brightness_to_level(brightness: int) -> int:
    """Map a Home Assistant brightness (0-255) to an njsPC dimmer level (0-100)."""
    return max(0, min(100, round(int(brightness) * 100 / 255)))
