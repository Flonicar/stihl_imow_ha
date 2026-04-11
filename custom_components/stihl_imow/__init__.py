"""Home Assistant Integration fuer STIHL iMOW Legacy API.

Mit Dank an die Vorarbeit des ioBroker imow Adapters von tombox.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import timedelta

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .api import ImowLegacyApiClient, create_imow_client_session
from .const import (
    CONF_EMAIL,
    CONF_POLL_INTERVAL,
    DEFAULT_POLL_INTERVAL_MINUTES,
    DOMAIN,
    PLATFORMS,
)
from .coordinator import ImowDataCoordinator

_LOGGER = logging.getLogger(__name__)


def _purge_legacy_vacuum_entities(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Alte vacuum-Plattform (vor v1.1.0) aus der Entity-Registry entfernen."""
    ent_reg = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(ent_reg, entry.entry_id):
        if entity.domain != "vacuum":
            continue
        uid = entity.unique_id or ""
        if entity.platform != DOMAIN and not uid.endswith("_vacuum"):
            continue
        _LOGGER.info(
            "Entferne veraltete Vacuum-Entity %s (ersetzt durch lawn_mower)",
            entity.entity_id,
        )
        ent_reg.async_remove(entity.entity_id)


@dataclass
class ImowRuntimeData:
    """Gebuendelte Laufzeitdaten der Integration."""

    api: ImowLegacyApiClient
    coordinator: ImowDataCoordinator
    session: aiohttp.ClientSession


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """YAML-Setup wird nicht verwendet."""
    return True


def poll_interval_from_entry(entry: ConfigEntry) -> timedelta:
    """Polling-Intervall aus den Entry-Optionen (Minuten)."""
    minutes = float(entry.options.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL_MINUTES))
    return timedelta(minutes=minutes)


async def _async_reload_on_options(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Setzt den Config Entry auf."""
    session = create_imow_client_session()
    api = ImowLegacyApiClient(
        session=session,
        email=entry.data[CONF_EMAIL],
        password=entry.data[CONF_PASSWORD],
    )

    # Logger dem Coordinator zentral bereitstellen.
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN]["logger"] = _LOGGER

    coordinator = ImowDataCoordinator(
        hass, api, update_interval=poll_interval_from_entry(entry)
    )
    try:
        await coordinator.async_config_entry_first_refresh()
    except Exception:
        await session.close()
        raise

    runtime = ImowRuntimeData(api=api, coordinator=coordinator, session=session)
    hass.data[DOMAIN][entry.entry_id] = runtime

    _purge_legacy_vacuum_entities(hass, entry)

    entry.async_on_unload(entry.add_update_listener(_async_reload_on_options))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Entlaedt den Config Entry sauber."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    runtime: ImowRuntimeData | None = hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    if runtime:
        await runtime.session.close()
    return unload_ok
