"""API-Client fuer STIHL iMOW Legacy (app.imow.stihl.com Backend)."""

from __future__ import annotations

from collections.abc import Mapping
from html.parser import HTMLParser
from typing import Any
from urllib.parse import parse_qs, urlparse

import aiohttp
from aiohttp.client_exceptions import ClientResponseError

from .const import API_BASE_URL, LEGACY_HEADERS, LOGIN_HEADERS, OAUTH_AUTHENTICATE_URL, OAUTH_AUTHORIZATION_URL


class _HiddenInputParser(HTMLParser):
    """Liest hidden/input Felder aus der Login-HTML."""

    def __init__(self) -> None:
        super().__init__()
        self.fields: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "input":
            return
        attr_map = dict(attrs)
        name = attr_map.get("name")
        value = attr_map.get("value")
        if name is not None and value is not None:
            self.fields[name] = value


class ImowLegacyApiClient:
    """Kapselt Authentifizierung und Endpunkte der alten iMOW API."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        email: str,
        password: str,
    ) -> None:
        self._session = session
        self._email = email
        self._password = password
        self._access_token: str | None = None

    @property
    def has_token(self) -> bool:
        """Gibt an, ob bereits ein Access-Token vorhanden ist."""
        return bool(self._access_token)

    @property
    def auth_headers(self) -> dict[str, str]:
        """Standard-Header fuer Legacy Requests inklusive Bearer Token."""
        if not self._access_token:
            raise RuntimeError("Not authenticated")
        headers = dict(LEGACY_HEADERS)
        headers["authorization"] = f"Bearer {self._access_token}"
        return headers

    async def async_login(self) -> None:
        """Fuehrt den alten OAuth-Form-Login (implicit flow) aus."""
        # Schritt 1: Auth-Seite laden (entweder HTML-Form oder direkte Redirect-Location).
        auth_location = await self._try_get_redirect_location(OAUTH_AUTHORIZATION_URL, headers=LOGIN_HEADERS)
        if auth_location:
            token = self._extract_access_token(auth_location)
            if token:
                self._access_token = token
                return

        async with self._session.get(OAUTH_AUTHORIZATION_URL, headers=LOGIN_HEADERS) as resp:
            resp.raise_for_status()
            body = await resp.text()

        parser = _HiddenInputParser()
        parser.feed(body)
        csrf_token = parser.fields.get("csrf-token")
        request_id = parser.fields.get("requestId")
        if not csrf_token or not request_id:
            raise RuntimeError("Login-Formulardaten konnten nicht gelesen werden (csrf-token/requestId fehlt)")

        post_headers = {
            "host": "oauth2.imow.stihl.com",
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "content-type": "application/x-www-form-urlencoded",
            "origin": "https://oauth2.imow.stihl.com",
            "accept-language": "de-de",
            "user-agent": LOGIN_HEADERS["user-agent"],
            "referer": (
                "https://oauth2.imow.stihl.com/authentication/"
                "?authorizationRedirectUrl=https%3A%2F%2Foauth2.imow.stihl.com%2Fauthorization"
                "%2F%3Fresponse_type%3Dtoken%26client_id%3D59714950-DD44-45E0-8A2F-6A93504A3C89"
                "%26redirect_uri%3Dstihl-imow-ios%253A%252F%252F%26state%3D9185387873156676264"
            ),
        }
        form = {
            "mail": self._email,
            "password": self._password,
            "csrf-token": csrf_token,
            "requestId": request_id,
        }
        location = await self._try_post_redirect_location(OAUTH_AUTHENTICATE_URL, data=form, headers=post_headers)
        if not location:
            raise RuntimeError("Login fehlgeschlagen: Keine Redirect-Location mit Token erhalten")

        token = self._extract_access_token(location)
        if not token:
            raise RuntimeError("Login fehlgeschlagen: access_token nicht gefunden")
        self._access_token = token

    async def async_get_mowers(self) -> list[dict[str, Any]]:
        """Liefert die Mower-Liste."""
        await self._ensure_login()
        async with self._session.get(f"{API_BASE_URL}/mowers/", headers=self.auth_headers) as resp:
            if resp.status == 401:
                await self.async_login()
                async with self._session.get(f"{API_BASE_URL}/mowers/", headers=self.auth_headers) as retry_resp:
                    retry_resp.raise_for_status()
                    data = await retry_resp.json()
            else:
                resp.raise_for_status()
                data = await resp.json()
        if not isinstance(data, list):
            return []
        return [item for item in data if isinstance(item, dict)]

    async def async_get_mower_details(self, mower_id: str) -> dict[str, Any]:
        """Liest Detailstatus fuer einen Mower."""
        await self._ensure_login()
        url = f"{API_BASE_URL}/mowers/{mower_id}/"
        async with self._session.get(url, headers=self.auth_headers) as resp:
            if resp.status == 401:
                await self.async_login()
                async with self._session.get(url, headers=self.auth_headers) as retry_resp:
                    retry_resp.raise_for_status()
                    return await retry_resp.json()
            resp.raise_for_status()
            return await resp.json()

    async def async_send_mower_action(
        self,
        mower_external_id: str,
        action_name: str,
        action_suffix: str | None = None,
    ) -> None:
        """Sendet eine Legacy-Aktion an /mower-actions/."""
        await self._ensure_login()
        payload: dict[str, str] = {
            "actionName": action_name,
            "actionValue": mower_external_id,
        }
        if action_suffix:
            payload["actionValue"] = f"{mower_external_id},{action_suffix}"

        url = f"{API_BASE_URL}/mower-actions/"
        async with self._session.post(url, headers=self.auth_headers, json=payload) as resp:
            if resp.status == 401:
                await self.async_login()
                async with self._session.post(url, headers=self.auth_headers, json=payload) as retry_resp:
                    retry_resp.raise_for_status()
                    return
            resp.raise_for_status()

    async def _ensure_login(self) -> None:
        if not self._access_token:
            await self.async_login()

    async def _try_get_redirect_location(
        self,
        url: str,
        headers: Mapping[str, str] | None = None,
    ) -> str | None:
        """Versucht 3xx-Redirects ohne Follow zu lesen."""
        try:
            async with self._session.get(url, headers=headers, allow_redirects=False) as resp:
                if 300 <= resp.status < 400:
                    return resp.headers.get("Location")
                return None
        except ClientResponseError:
            return None

    async def _try_post_redirect_location(
        self,
        url: str,
        data: Mapping[str, str],
        headers: Mapping[str, str],
    ) -> str | None:
        """Versucht Redirect-Location des Login-POSTs zu lesen."""
        async with self._session.post(
            url,
            data=data,
            headers=headers,
            allow_redirects=False,
        ) as resp:
            if 300 <= resp.status < 400:
                return resp.headers.get("Location")
            # Fallback: Wenn der Server doch HTML liefert.
            text = await resp.text()
            location = self._extract_location_from_html_meta(text)
            if location:
                return location
            resp.raise_for_status()
            return None

    def _extract_access_token(self, location: str) -> str | None:
        """Extrahiert access_token aus URL-Fragment oder Query."""
        parsed = urlparse(location)
        fragment_values = parse_qs(parsed.fragment)
        query_values = parse_qs(parsed.query)
        token = fragment_values.get("access_token", [None])[0]
        if token:
            return token
        return query_values.get("access_token", [None])[0]

    def _extract_location_from_html_meta(self, html: str) -> str | None:
        marker = "url="
        lower = html.lower()
        idx = lower.find(marker)
        if idx == -1:
            return None
        return html[idx + len(marker) :].split('"', 1)[0].split("'", 1)[0].strip()
