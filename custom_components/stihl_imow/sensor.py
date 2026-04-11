"""Sensoren fuer STIHL iMOW Legacy."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Callable

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import ImowRuntimeData
from .const import DOMAIN
from .coordinator import ImowDataCoordinator, ImowMowerData


@dataclass(frozen=True, kw_only=True)
class ImowSensorDescription(SensorEntityDescription):
    value_fn: Callable[[ImowMowerData], str | int | datetime | None]


SENSOR_TYPES: tuple[ImowSensorDescription, ...] = (
    ImowSensorDescription(
        key="battery",
        name="Batterie",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        value_fn=lambda mower: mower.battery_level,
    ),
    ImowSensorDescription(
        key="status_text",
        name="Status",
        value_fn=lambda mower: mower.status_text,
    ),
    ImowSensorDescription(
        key="main_state",
        name="Hauptzustand",
        native_unit_of_measurement=None,
        value_fn=lambda mower: mower.main_state,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    ImowSensorDescription(
        key="next_mowing_time",
        name="Naechste Maehzeit",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda mower: mower.next_mowing_time,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    runtime: ImowRuntimeData = hass.data[DOMAIN][entry.entry_id]
    coordinator = runtime.coordinator
    entities: list[ImowSensorEntity] = []
    for mower_id in coordinator.data:
        for description in SENSOR_TYPES:
            entities.append(ImowSensorEntity(coordinator, mower_id, description))
    async_add_entities(entities)


class ImowSensorEntity(CoordinatorEntity[ImowDataCoordinator], SensorEntity):
    """Einzelner iMOW Sensor."""

    entity_description: ImowSensorDescription

    def __init__(
        self,
        coordinator: ImowDataCoordinator,
        mower_id: str,
        description: ImowSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self._mower_id = mower_id
        self.entity_description = description
        self._attr_unique_id = f"{mower_id}_{description.key}"

    @property
    def _mower(self) -> ImowMowerData:
        return self.coordinator.data[self._mower_id]

    @property
    def name(self) -> str | None:
        return f"{self._mower.name} {self.entity_description.name}"

    @property
    def native_value(self):
        return self.entity_description.value_fn(self._mower)

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._mower_id)},
            name=self._mower.name,
            manufacturer="STIHL",
            model=str(self._mower.raw.get("deviceTypeDescription", "iMOW")),
        )
