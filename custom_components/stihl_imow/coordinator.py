"""DataUpdateCoordinator fuer STIHL iMOW Legacy."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import ImowLegacyApiClient
from .const import DEFAULT_POLL_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


@dataclass
class ImowMowerData:
    """Normalisierte Mower-Daten fuer Entities."""

    mower_id: str
    name: str
    external_id: str | None
    raw: dict[str, Any]

    @property
    def battery_level(self) -> int | None:
        candidates = [
            ("battery", "chargeLevel"),
            ("battery", "chargelevel"),
            ("batteryState", "chargeLevel"),
            ("mowerStatus", "batteryPercent"),
            ("batteryPercent",),
            ("batteryLevel",),
        ]
        value = _deep_find(self.raw, candidates)
        return _as_int(value)

    @property
    def status_text(self) -> str | None:
        candidates = [
            ("mowerStatus", "statusDescription"),
            ("statusDescription",),
            ("statusText",),
            ("status",),
            ("mowerStatus", "status"),
        ]
        value = _deep_find(self.raw, candidates)
        return str(value) if value is not None else None

    @property
    def next_mowing_time(self) -> datetime | None:
        candidates = [
            ("nextMowingTime",),
            ("nextMowingStart",),
            ("calendar", "nextStartTime"),
            ("nextStartTime",),
            ("nextOperation", "startTime"),
        ]
        raw_value = _deep_find(self.raw, candidates)
        if raw_value is None:
            return None
        parsed = dt_util.parse_datetime(str(raw_value))
        return parsed

    @property
    def latitude(self) -> float | None:
        candidates = [
            ("gps", "latitude"),
            ("position", "latitude"),
            ("location", "latitude"),
            ("latitude",),
        ]
        return _as_float(_deep_find(self.raw, candidates))

    @property
    def longitude(self) -> float | None:
        candidates = [
            ("gps", "longitude"),
            ("position", "longitude"),
            ("location", "longitude"),
            ("longitude",),
        ]
        return _as_float(_deep_find(self.raw, candidates))


class ImowDataCoordinator(DataUpdateCoordinator[dict[str, ImowMowerData]]):
    """Koordiniert Polling fuer alle iMOW Geraete."""

    def __init__(self, hass: HomeAssistant, api: ImowLegacyApiClient) -> None:
        super().__init__(
            hass,
            logger=hass.data[DOMAIN]["logger"],
            name="stihl_imow_legacy",
            update_interval=DEFAULT_POLL_INTERVAL,
        )
        self.api = api

    async def _async_update_data(self) -> dict[str, ImowMowerData]:
        try:
            _LOGGER.debug("Coordinator update started")
            mowers = await self.api.async_get_mowers()
            _LOGGER.debug("Coordinator received %s mower entries", len(mowers))
            result: dict[str, ImowMowerData] = {}
            for mower in mowers:
                mower_id = str(mower.get("id"))
                if not mower_id or mower_id == "None":
                    continue
                details = await self.api.async_get_mower_details(mower_id)
                merged = dict(mower)
                merged.update(details)
                name = (
                    str(merged.get("name"))
                    if merged.get("name")
                    else f"iMOW {mower_id}"
                )
                result[mower_id] = ImowMowerData(
                    mower_id=mower_id,
                    name=name,
                    external_id=_as_str(merged.get("externalId")),
                    raw=merged,
                )
            _LOGGER.debug("Coordinator update finished with %s mapped mowers", len(result))
            return result
        except Exception as err:  # noqa: BLE001
            _LOGGER.exception("Coordinator update failed")
            raise UpdateFailed(f"Fehler beim Laden der iMOW Daten: {err}") from err


def _deep_find(data: dict[str, Any], candidate_paths: list[tuple[str, ...]]) -> Any:
    for path in candidate_paths:
        current: Any = data
        found = True
        for part in path:
            if not isinstance(current, dict) or part not in current:
                found = False
                break
            current = current[part]
        if found and current is not None:
            return current
    return None


def _as_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(float(str(value)))
    except (TypeError, ValueError):
        return None


def _as_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(str(value))
    except (TypeError, ValueError):
        return None


def _as_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None
