"""Device Tracker fuer STIHL iMOW Legacy."""

from __future__ import annotations

from homeassistant.components.device_tracker import SourceType
from homeassistant.components.device_tracker.config_entry import TrackerEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import ImowRuntimeData
from .const import DOMAIN
from .coordinator import ImowDataCoordinator, ImowMowerData


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    runtime: ImowRuntimeData = hass.data[DOMAIN][entry.entry_id]
    coordinator = runtime.coordinator
    entities = [ImowTrackerEntity(coordinator, mower_id) for mower_id in coordinator.data]
    async_add_entities(entities)


class ImowTrackerEntity(CoordinatorEntity[ImowDataCoordinator], TrackerEntity):
    """Tracker fuer die zuletzt bekannte Position."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: ImowDataCoordinator, mower_id: str) -> None:
        super().__init__(coordinator)
        self._mower_id = mower_id
        self._attr_unique_id = f"{mower_id}_tracker"
        self._attr_name = "Position"

    @property
    def _mower(self) -> ImowMowerData:
        return self.coordinator.data[self._mower_id]

    @property
    def latitude(self) -> float | None:
        return self._mower.latitude

    @property
    def longitude(self) -> float | None:
        return self._mower.longitude

    @property
    def location_accuracy(self) -> int:
        return 20

    @property
    def source_type(self) -> SourceType:
        return SourceType.GPS

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._mower_id)},
            name=self._mower.name,
            manufacturer="STIHL",
            model=str(self._mower.raw.get("deviceTypeDescription", "iMOW")),
        )
