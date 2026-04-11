"""Vacuum Entity fuer STIHL iMOW Legacy."""

from __future__ import annotations

from typing import Any

from homeassistant.components.vacuum import (
    StateVacuumEntity,
    VacuumActivity,
    VacuumEntityFeature,
)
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
    entities = [
        ImowVacuumEntity(coordinator, runtime, mower_id)
        for mower_id in coordinator.data
    ]
    async_add_entities(entities)


class ImowVacuumEntity(CoordinatorEntity[ImowDataCoordinator], StateVacuumEntity):
    """Steuerbares Vacuum Device fuer einen Mower."""

    _attr_supported_features = (
        VacuumEntityFeature.START | VacuumEntityFeature.STOP | VacuumEntityFeature.RETURN_HOME
    )

    def __init__(self, coordinator: ImowDataCoordinator, runtime: ImowRuntimeData, mower_id: str) -> None:
        super().__init__(coordinator)
        self._runtime = runtime
        self._mower_id = mower_id
        self._attr_unique_id = f"{mower_id}_vacuum"

    @property
    def _mower(self) -> ImowMowerData:
        return self.coordinator.data[self._mower_id]

    @property
    def name(self) -> str | None:
        return f"{self._mower.name} Vacuum"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._mower_id)},
            name=self._mower.name,
            manufacturer="STIHL",
            model=str(self._mower.raw.get("deviceTypeDescription", "iMOW")),
        )

    @property
    def available(self) -> bool:
        return self._mower_id in self.coordinator.data

    @property
    def activity(self) -> VacuumActivity | None:
        """HA 2026.4+: Zustand ueber VacuumActivity statt STATE_* aus homeassistant.const."""
        status = (self._mower.status_text or "").lower()
        if "dock" in status:
            return VacuumActivity.DOCKED
        if "return" in status or "home" in status:
            return VacuumActivity.RETURNING
        if any(x in status for x in ("mow", "cut", "mähen", "maehen", "edge")):
            return VacuumActivity.CLEANING
        return VacuumActivity.IDLE

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "mower_id": self._mower_id,
            "external_id": self._mower.external_id,
            "status_text": self._mower.status_text,
        }

    async def async_start(self) -> None:
        """Startet Maehvorgang ueber edgeMowing."""
        if not self._mower.external_id:
            return
        await self._runtime.api.async_send_mower_action(self._mower.external_id, "edgeMowing")
        await self.coordinator.async_request_refresh()

    async def async_stop(self, **kwargs: Any) -> None:
        """Legacy-Stop: sendet toDocking statt Hard-Stop auf der Flaeche."""
        await self.async_return_to_base(**kwargs)

    async def async_return_to_base(self, **kwargs: Any) -> None:
        """Sendet toDocking."""
        if not self._mower.external_id:
            return
        await self._runtime.api.async_send_mower_action(self._mower.external_id, "toDocking")
        await self.coordinator.async_request_refresh()
