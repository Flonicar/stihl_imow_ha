"""Sensoren fuer STIHL iMOW Legacy."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable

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
from .const import DOMAIN, RAW_JSON_MAX_ATTRIBUTE_BYTES
from .coordinator import ImowDataCoordinator, ImowMowerData


def _truncate_utf8(s: str, max_bytes: int) -> tuple[str, bool]:
    """Kuerzt s so, dass die UTF-8-Kodierung hoechstens max_bytes lang ist."""
    data = s.encode("utf-8")
    if len(data) <= max_bytes:
        return s, False
    cut = data[:max_bytes]
    while cut:
        try:
            return cut.decode("utf-8"), True
        except UnicodeDecodeError:
            cut = cut[:-1]
    return "", True


def _json_attr_size(attrs: dict[str, Any]) -> int:
    """Groesse wie HA: UTF-8-Laenge von json.dumps(alle Attribute)."""
    return len(json.dumps(attrs, ensure_ascii=False, default=str).encode("utf-8"))


def _raw_json_attributes(mower: ImowMowerData) -> dict[str, Any]:
    text = mower.raw_json_text()
    total_chars = len(text)
    caps = (
        RAW_JSON_MAX_ATTRIBUTE_BYTES,
        12000,
        8000,
        4000,
        2000,
    )
    for cap in caps:
        payload, _t = _truncate_utf8(text, cap)
        attrs: dict[str, Any] = {"raw_json": payload}
        if payload != text:
            attrs["raw_json_truncated"] = True
            attrs["raw_json_total_chars"] = total_chars
        if _json_attr_size(attrs) < 16384:
            return attrs
    payload, _ = _truncate_utf8(text, 1000)
    return {
        "raw_json": payload,
        "raw_json_truncated": True,
        "raw_json_total_chars": total_chars,
    }


@dataclass(frozen=True, kw_only=True)
class ImowSensorDescription(SensorEntityDescription):
    value_fn: Callable[[ImowMowerData], str | int | datetime | None]
    attributes_fn: Callable[[ImowMowerData], dict[str, Any]] | None = None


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
    ImowSensorDescription(
        key="raw_json",
        name="Rohdaten JSON",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=True,
        icon="mdi:code-json",
        native_unit_of_measurement="Zeichen",
        value_fn=lambda mower: len(mower.raw_json_text()),
        attributes_fn=_raw_json_attributes,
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
    def extra_state_attributes(self) -> dict[str, Any]:
        fn = self.entity_description.attributes_fn
        if fn is not None:
            return fn(self._mower)
        return {}

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._mower_id)},
            name=self._mower.name,
            manufacturer="STIHL",
            model=str(self._mower.raw.get("deviceTypeDescription", "iMOW")),
        )
