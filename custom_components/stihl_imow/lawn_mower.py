"""Rasenmaeher-Entity (LawnMower) fuer STIHL iMOW Legacy."""

from __future__ import annotations

from typing import Any

from homeassistant.components.lawn_mower import (
    LawnMowerActivity,
    LawnMowerEntity,
    LawnMowerEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import ImowRuntimeData
from .const import DOMAIN
from .coordinator import ImowDataCoordinator, ImowMowerData


def _activity_from_main_state(main_state: int | None) -> LawnMowerActivity | None:
    if main_state is None:
        return None
    if main_state == 1:
        return LawnMowerActivity.ERROR
    if main_state in (6, 7):
        return LawnMowerActivity.DOCKED
    if main_state == 5:
        return LawnMowerActivity.MOWING
    if main_state == 11:
        return LawnMowerActivity.RETURNING
    if main_state in (0, 2, 3, 4, 8, 9, 10, 12, 13, 14):
        return LawnMowerActivity.PAUSED
    return LawnMowerActivity.PAUSED


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    runtime: ImowRuntimeData = hass.data[DOMAIN][entry.entry_id]
    coordinator = runtime.coordinator
    entities = [
        ImowLawnMowerEntity(coordinator, runtime, mower_id)
        for mower_id in coordinator.data
    ]
    async_add_entities(entities)


class ImowLawnMowerEntity(CoordinatorEntity[ImowDataCoordinator], LawnMowerEntity):
    """Steuerung wie in der Legacy-App: Kantenmaehen, Heimfahrt (kein echtes Pause-Kommando)."""

    _attr_supported_features = LawnMowerEntityFeature.START_MOWING | LawnMowerEntityFeature.DOCK

    def __init__(
        self,
        coordinator: ImowDataCoordinator,
        runtime: ImowRuntimeData,
        mower_id: str,
    ) -> None:
        super().__init__(coordinator)
        self._runtime = runtime
        self._mower_id = mower_id
        self._attr_unique_id = f"{mower_id}_lawn_mower"

    @property
    def _mower(self) -> ImowMowerData:
        return self.coordinator.data[self._mower_id]

    @property
    def name(self) -> str | None:
        return self._mower.name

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
    def activity(self) -> LawnMowerActivity | None:
        return _activity_from_main_state(self._mower.main_state)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "mower_id": self._mower_id,
            "external_id": self._mower.external_id,
            "main_state": self._mower.main_state,
            "extra_status": self._mower.extra_status,
            "status_text": self._mower.status_text,
        }

    async def async_start_mowing(self) -> None:
        """Startet Kantenmaehen (edgeMowing), analog ioBroker / alter Vacuum-Start."""
        if not self._mower.external_id:
            return
        await self._runtime.api.async_send_mower_action(self._mower.external_id, "edgeMowing")
        await self.coordinator.async_request_refresh()

    async def async_dock(self) -> None:
        """Heimfahrt zur Ladestation (toDocking)."""
        if not self._mower.external_id:
            return
        await self._runtime.api.async_send_mower_action(self._mower.external_id, "toDocking")
        await self.coordinator.async_request_refresh()
