# Changelog

## [1.1.4] - 2026-04-11
- **Optionen / HA 2026.4+:** Options-Flow setzt `config_entry` nicht mehr manuell (read-only Property). Behebt HTTP 500 beim Oeffnen von **Integration konfigurieren** (`AttributeError: property 'config_entry' ... has no setter`).

## [1.1.3] - 2026-04-11
- **Optionen:** Abfrageintervall in Minuten konfigurierbar (wie ioBroker `interval`, Minimum 0.5, Maximum 1440). Einstellungen: Integration **STIHL iMOW** → **Konfigurieren**. Nach Speichern wird die Integration neu geladen.

## [1.1.2] - 2026-04-11
- **Rohdaten JSON:** Attribut `raw_json` wurde von Home Assistant verworfen, wenn alle Attribute (als JSON) **> ca. 16 KiB** sind. Integration kuerzt jetzt UTF-8-sicher und prueft `json.dumps`-Groesse; bei Bedarf `raw_json_truncated` / `raw_json_total_chars`. Sensor ist wieder **standardmaessig aktiv**.
- Beim Start werden **verwaiste `vacuum.*`-Entitaeten** dieser Config-Entry entfernt (Nachzug von vor v1.1.0); Steuerung bleibt `lawn_mower`.

## [1.1.1] - 2026-04-11
- Diagnose-Sensor **Rohdaten JSON** (standardmaessig deaktiviert): Zustand = Laenge des Payloads in Zeichen; Attribut `raw_json` = merged API-JSON wie ioBroker `.{id}.json`. Sehr lange Antworten werden gekappt (`raw_json_truncated`, `raw_json_total_chars`).

## [1.1.0] - 2026-04-11
- **Breaking:** Steuer-Entity wechselt von `vacuum` auf `lawn_mower` (korrekte Geraeteklasse in Home Assistant). Alte `vacuum.*`-Entitaeten ggf. manuell loeschen; Automatisierungen auf `lawn_mower.*` und Dienste `lawn_mower.start_mowing` / `lawn_mower.dock` umstellen.
- **Datenpfade Legacy-API:** Batterie aus `status.chargeLevel`, Status aus `status.mainState` / `status.extraStatus` (Fehler) bzw. Kurztexte wie im ioBroker-/imow-webapi-Umfeld; GPS aus `coordinateLatitude` / `coordinateLongitude`. Behebt zuvor leere Sensoren.
- Zusaetzlicher Diagnose-Sensor **Hauptzustand** (numerischer `mainState`).
- Rasenmaeher: Attribute `main_state`, `extra_status`, `status_text` an der `lawn_mower`-Entity.

## [1.0.7] - 2026-04-11
- OAuth: Login-Formular wird wieder immer ueber `GET /authorization/` mit Redirect-Follow geladen (wie vor v1.0.5). Wenn der erste 302 nur auf `/authentication/` ohne `authorizationRedirectUrl` zeigt, fehlte der Client-Kontext und STIHL antwortete nach dem POST mit `unauthorized_client: Invalid client id`.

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
