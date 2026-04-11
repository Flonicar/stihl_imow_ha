"""Config Flow fuer STIHL iMOW Legacy."""

from __future__ import annotations

import logging

import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD

from .api import ImowLegacyApiClient, ImowLegacyNetworkError
from .const import CONF_EMAIL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class ImowConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Konfigurationsdialog in der HA UI."""

    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            email = user_input[CONF_EMAIL]
            password = user_input[CONF_PASSWORD]
            try:
                session = aiohttp.ClientSession(
                    cookie_jar=aiohttp.CookieJar(unsafe=True),
                    skip_auto_headers={"User-Agent"},
                )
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
