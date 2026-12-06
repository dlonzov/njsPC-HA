"""Pump implementation for njsPC-HA"""
from __future__ import annotations

from typing import Any
from collections.abc import Mapping
import math

from homeassistant.components.sensor import (
    SensorEntity,
    SensorStateClass,
    SensorDeviceClass,
)
from homeassistant.const import UnitOfPower, UnitOfVolumeFlowRate

from .entity import PoolEquipmentEntity, NjsPCHAdata

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
)


from .util import pump_is_running
from .const import (
    RPM,
    EVENT_PUMP,
    EVENT_AVAILABILITY,
    WATTS,
    FLOW,
    MIN_FLOW,
    MAX_FLOW,
    PoolEquipmentClass,
)

class PumpProgramSensor(PoolEquipmentEntity, SensorEntity):
    """Program Pump Sensor for njsPC-HA"""

    def __init__(self, coordinator: NjsPCHAdata, pump: Any) -> None:
        """Initialize the sensor."""
        super().__init__(
            coordinator=coordinator,
            equipment_class=PoolEquipmentClass.PUMP,
            data=pump,
        )
        self._value = None
        self._relay = None
        self._command = None
        self._pump_type = pump["type"]["name"]

        if "relay" in pump:
            self._relay = pump["relay"]
        if "command" in pump:
            self._command = pump["command"]
        self.get_program()
        self._available = True

    def get_program(self) -> None:
        """Get the program value from data"""
        if self._pump_type == 'sf' and self._relay > 0:
            self._value = f"Program #{int(math.log2(self._relay)) + 1}"
        elif self._pump_type == 'hwrly' and self._command > 0:
            self._value = f'Program #{self._command}'
        else:
            self._value = "Off"


    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        if (
            self.coordinator.data["event"] == EVENT_PUMP
            and self.coordinator.data["id"] == self.equipment_id
            and ("command" in self.coordinator.data or "relay" in self.coordinator.data)
        ):
            if "command" in self.coordinator.data:
                self._available = True
                self._command = self.coordinator.data["command"]
            if "relay" in self.coordinator.data:
                self._available = True
                self._relay = self.coordinator.data["relay"]
            if "command" not in self.coordinator.data and "relay" not in self.coordinator.data:
                self._available = False
                self._value = None
            self.get_program()
            self.async_write_ha_state()
        elif self.coordinator.data["event"] == EVENT_AVAILABILITY:
            self._available = self.coordinator.data["available"]
            self.async_write_ha_state()

    @property
    def should_poll(self) -> bool:
        return False

    @property
    def available(self) -> bool:
        return self._available

    @property
    def name(self) -> str:
        """Name of the sensor"""
        return "Program"

    @property
    def unique_id(self) -> str:
        """ID of the sensor"""
        return f"{self.coordinator.controller_id}_{self.equipment_class}_{self.equipment_id}_program"

    @property
    def native_value(self) -> int:
        """Raw value of the sensor"""
        return self._value

    @property
    def icon(self) -> str:
        return "mdi:speedometer"



class PumpSpeedSensor(PoolEquipmentEntity, SensorEntity):
    """RPM Pump Sensor for njsPC-HA"""

    def __init__(self, coordinator: NjsPCHAdata, pump: Any) -> None:
        """Initialize the sensor."""
        super().__init__(
            coordinator=coordinator,
            equipment_class=PoolEquipmentClass.PUMP,
            data=pump,
        )
        self._value = None
        if RPM in pump:
            self._value = pump[RPM]
        self._available = True
        self._state_attributes: dict[str, Any] = dict([])
        if "minSpeed" in pump:
            self._state_attributes["min_speed"] = pump["minSpeed"]
        if "maxSpeed" in pump:
            # Scalar. A 1-tuple here surfaced in the state as "(3450,)".
            self._state_attributes["max_speed"] = pump["maxSpeed"]

    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        if (
            self.coordinator.data["event"] == EVENT_PUMP
            and self.coordinator.data["id"] == self.equipment_id
            and RPM in self.coordinator.data
        ):
            if RPM in self.coordinator.data:
                self._available = True
                self._value = self.coordinator.data[RPM]
            else:
                self._available = False
                self._value = None
            self.async_write_ha_state()
        elif self.coordinator.data["event"] == EVENT_AVAILABILITY:
            self._available = self.coordinator.data["available"]
            self.async_write_ha_state()

    @property
    def should_poll(self) -> bool:
        return False

    @property
    def available(self) -> bool:
        return self._available

    @property
    def name(self) -> str:
        """Name of the sensor"""
        return "Speed"

    @property
    def unique_id(self) -> str:
        """ID of the sensor"""
        return f"{self.coordinator.controller_id}_{self.equipment_class}_{self.equipment_id}_speed"

    @property
    def state_class(self) -> SensorStateClass:
        """State class of the sensor"""
        return SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> int:
        """Raw value of the sensor"""
        return self._value

    @property
    def native_unit_of_measurement(self) -> str:
        """Unit of measurement of the sensor"""
        return "RPM"

    @property
    def icon(self) -> str:
        return "mdi:speedometer"

    @property
    def extra_state_attributes(self) -> Mapping[str, Any] | None:
        """Return entity specific state attributes."""
        return self._state_attributes


class PumpPowerSensor(PoolEquipmentEntity, SensorEntity):
    """Watts Pump Sensor for njsPC-HA"""

    def __init__(self, coordinator, pump):
        """Initialize the sensor."""
        super().__init__(
            coordinator=coordinator,
            equipment_class=PoolEquipmentClass.PUMP,
            data=pump,
        )
        self._value = None
        if WATTS in pump:
            self._value = pump[WATTS]
        self._available = True
        self._attr_has_entity_name = True

    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        if (
            self.coordinator.data["event"] == EVENT_PUMP
            and self.coordinator.data["id"] == self.equipment_id
            and WATTS
            in self.coordinator.data  # make sure the data we are looking for is in the coordinator data
        ):
            self._value = self.coordinator.data[WATTS]
            self.async_write_ha_state()
        elif self.coordinator.data["event"] == EVENT_AVAILABILITY:
            self._available = self.coordinator.data["available"]
            self.async_write_ha_state()

    @property
    def should_poll(self) -> bool:
        return False

    @property
    def available(self) -> bool:
        return self._available

    @property
    def name(self) -> str:
        """Name of the sensor"""
        return "Watts"

    @property
    def unique_id(self) -> str:
        """ID of the sensor"""
        return f"{self.coordinator.controller_id}_{self.equipment_class}_{self.equipment_id}_power"

    @property
    def state_class(self) -> str:
        """State class of the sensor"""
        return SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> str:
        """Raw value of the sensor"""
        return self._value

    @property
    def device_class(self) -> SensorDeviceClass:
        """The sensor device class for the sensor"""
        # return DEVICE_CLASS_POWER
        return SensorDeviceClass.POWER

    @property
    def native_unit_of_measurement(self) -> str:
        return UnitOfPower.WATT


class PumpFlowSensor(PoolEquipmentEntity, SensorEntity):
    """Flow Pump Sensor for njsPC-HA"""

    def __init__(self, coordinator: NjsPCHAdata, pump: Any) -> None:
        """Initialize the sensor."""
        super().__init__(
            coordinator=coordinator,
            equipment_class=PoolEquipmentClass.PUMP,
            data=pump,
        )
        self._value = None
        if FLOW in pump:
            self._value = pump[FLOW]
        self._available = True
        self._state_attributes: dict[str, Any] = dict([])
        if MIN_FLOW in pump:
            self._state_attributes["min_flow"] = pump[MIN_FLOW]
        if MAX_FLOW in pump:
            self._state_attributes["max_flow"] = pump[MAX_FLOW]
        self._flow_units = "gpm"
        units = pump.get("flowUnits") or pump.get("units") or {}
        if isinstance(units, dict) and units.get("name"):
            self._flow_units = str(units["name"]).lower()
        self._attr_has_entity_name = True

    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        if (
            self.coordinator.data["event"] == EVENT_PUMP
            and self.coordinator.data["id"] == self.equipment_id
            and FLOW
            in self.coordinator.data  # make sure the data we are looking for is in the coordinator data
        ):
            self._value = self.coordinator.data[FLOW]
            self.async_write_ha_state()
        elif self.coordinator.data["event"] == EVENT_AVAILABILITY:
            self._available = self.coordinator.data["available"]
            self.async_write_ha_state()

    @property
    def should_poll(self) -> bool:
        return False

    @property
    def available(self) -> bool:
        return self._available

    @property
    def name(self) -> str:
        """Name of the sensor"""
        return "Flow"

    @property
    def unique_id(self) -> str:
        """ID of the sensor"""
        return f"{self.coordinator.controller_id}_{self.equipment_class}_{self.equipment_id}_flow"

    @property
    def state_class(self) -> SensorStateClass:
        """State class of the sensor"""
        return SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> int:
        """Raw value of the sensor"""
        return self._value

    @property
    def native_unit_of_measurement(self) -> str:
        """Unit of measurement of the sensor.

        Home Assistant's volume-flow units are gal/min and L/min. The old
        "gpm" string was not a recognized unit.
        """
        if self._flow_units in {"lpm", "l/min", "l"}:
            return UnitOfVolumeFlowRate.LITERS_PER_MINUTE
        return UnitOfVolumeFlowRate.GALLONS_PER_MINUTE

    @property
    def icon(self) -> str:
        return "mdi:pump"

    @property
    def extra_state_attributes(self) -> Mapping[str, Any] | None:
        """Return entity specific state attributes."""
        return self._state_attributes


class PumpOnSensor(PoolEquipmentEntity, BinarySensorEntity):
    """The current running state for a pump"""

    def __init__(self, coordinator: NjsPCHAdata, pump: Any) -> None:
        """Initialize the sensor."""
        super().__init__(
            coordinator=coordinator,
            equipment_class=PoolEquipmentClass.PUMP,
            data=pump,
        )
        self._value = False
        self._rpm = None
        self._watts = None
        self._flow = None
        self._relay = None
        self._apply_running_fields(pump)
        self._available = True
        self._attr_has_entity_name = True

    def _apply_running_fields(self, payload: dict[str, Any]) -> None:
        """Merge one pump payload and recompute running state.

        A socket event often carries only the field that changed. Dropping
        to off because rpm was omitted made IntelliFlo pumps flicker.
        """
        if "relay" in payload:
            self._relay = payload["relay"]
        if RPM in payload:
            self._rpm = payload[RPM]
        if WATTS in payload:
            self._watts = payload[WATTS]
        if FLOW in payload:
            self._flow = payload[FLOW]
        snapshot: dict[str, Any] = {}
        if self._relay is not None:
            snapshot["relay"] = self._relay
        if self._rpm is not None:
            snapshot[RPM] = self._rpm
        if self._watts is not None:
            snapshot[WATTS] = self._watts
        if self._flow is not None:
            snapshot[FLOW] = self._flow
        running = pump_is_running(snapshot)
        if running is not None:
            self._value = running

    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        if (
            self.coordinator.data["event"] == EVENT_PUMP
            and self.coordinator.data["id"] == self.equipment_id
        ):
            self._apply_running_fields(self.coordinator.data)
            self._available = True
            self.async_write_ha_state()
        elif self.coordinator.data["event"] == EVENT_AVAILABILITY:
            self._available = self.coordinator.data["available"]
            self.async_write_ha_state()

    @property
    def should_poll(self) -> bool:
        return False

    @property
    def available(self) -> bool:
        return self._available

    @property
    def name(self) -> str | None:
        """Name of the sensor"""
        return "Running State"

    @property
    def unique_id(self) -> str | None:
        """ID of the sensor"""
        return f"{self.coordinator.controller_id}_{self.equipment_class}_{self.equipment_id}_ison"

    @property
    def native_value(self) -> bool | None:
        """Raw value of the sensor"""
        return self._value

    @property
    def is_on(self) -> bool:
        """Return if the pump is running."""
        return self._value

    @property
    def icon(self) -> str:
        if self._value is True:
            return "mdi:pump"
        return "mdi:pump-off"
