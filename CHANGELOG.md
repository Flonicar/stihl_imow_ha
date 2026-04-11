# Changelog

## [1.0.6] - 2026-04-11
- Kompatibilitaet Home Assistant 2026.4+: `vacuum` nutzt `VacuumActivity` statt entfernter Konstanten `STATE_DOCKED` / `STATE_IDLE` / `STATE_RETURNING` aus `homeassistant.const`. Zusaetzlich Heuristik fuer Maehvorgang (`cleaning`).

## [1.0.5] - 2026-04-06
- OAuth: Wenn `/authorization/` mit 302 auf die Login-Seite antwortet, wird die Formular-HTML jetzt von dieser `Location`-URL geladen (wie ein einzelner Axios-GET im ioBroker-Adapter), statt einen zweiten Request erneut von `/authorization/` zu starten.

## [1.0.4] - 2026-04-06
- `aiohttp.ClientSession` nutzt optional `TCPConnector` mit `ThreadedResolver` (libc-`getaddrinfo` im Thread) statt des Standard-`AsyncResolver` (aiodns). Das kann DNS-Timeouts in Home Assistant mit AdGuard, Pi-hole oder langsamen Upstreams vermeiden.

## [1.0.3] - 2026-04-06
- DNS-/Verbindungsfehler zu `oauth2.imow.stihl.com` werden als eigene Meldung im Config Flow angezeigt (`cannot_connect`); `ClientConnectorError` wird beim Redirect-Folgen nicht mehr verschluckt.

## [1.0.2] - 2026-04-06
- OAuth-Login: Redirect-Kette nach dem Formular-POST manuell verfolgen (relative `Location`, Zwischen-Redirects, Meta-Refresh), bis `access_token` im Fragment oder in der Query steht; OAuth-Fehler aus der URL werden geloggt.

## [1.0.1] - 2026-04-06
- Verbessertes Debug-Logging für den Authentifizierungs-Prozess und den DataUpdateCoordinator hinzugefügt.

## [1.0.0] - 2026-04-06
- Initialer Release des Legacy-Ports (basierend auf ioBroker imow Logik).
- Unterstuetzung fuer aeltere iMOW Modelle (u. a. RMI 422 PC, 522 C, 632 C/PC, 652 PC).
- Fix fuer User-Agent Authentifizierungsprobleme.
- Implementierung des DataUpdateCoordinators fuer stabiles Polling.
