"""Config Flow fuer STIHL iMOW Legacy."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult

from .api import ImowLegacyApiClient, ImowLegacyNetworkError, create_imow_client_session
from .const import (
    CONF_EMAIL,
    CONF_POLL_INTERVAL,
    DEFAULT_POLL_INTERVAL_MINUTES,
    DOMAIN,
    MAX_POLL_INTERVAL_MINUTES,
    MIN_POLL_INTERVAL_MINUTES,
)

_LOGGER = logging.getLogger(__name__)


class ImowConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Konfigurationsdialog in der HA UI."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> ImowOptionsFlow:
        return ImowOptionsFlow(config_entry)

    async def async_step_user(self, user_input: dict | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            email = user_input[CONF_EMAIL]
            password = user_input[CONF_PASSWORD]
            try:
                session = create_imow_client_session()
                try:
                    api = ImowLegacyApiClient(session=session, email=email, password=password)
                    await api.async_login()
                finally:
                    await session.close()
            except ImowLegacyNetworkError:
                _LOGGER.warning("Config flow: Netzwerk/DNS zu Stihl fehlgeschlagen fuer %s", email)
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Config flow auth test failed for %s", email)
                errors["base"] = "auth"
            else:
                _LOGGER.debug("Config flow auth test successful for %s", email)
                await self.async_set_unique_id(email.lower())
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=f"STIHL iMOW ({email})", data=user_input)

        schema = vol.Schema(
            {
                vol.Required(CONF_EMAIL): str,
                vol.Required(CONF_PASSWORD): str,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)


class ImowOptionsFlow(config_entries.OptionsFlow):
    """Optionen: Abfrageintervall (wie ioBroker config.interval in Minuten)."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self.config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = float(
            self.config_entry.options.get(
                CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL_MINUTES
            )
        )
        schema = vol.Schema(
            {
                vol.Required(CONF_POLL_INTERVAL, default=current): vol.All(
                    vol.Coerce(float),
                    vol.Range(
                        min=MIN_POLL_INTERVAL_MINUTES,
                        max=MAX_POLL_INTERVAL_MINUTES,
                    ),
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
