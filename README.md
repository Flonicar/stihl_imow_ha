# Stihl iMow Legacy für Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
![Version](https://img.shields.io/badge/version-1.1.4-blue.svg)
[![Community Forum](https://img.shields.io/badge/community-forum-brightgreen.svg)](https://community.home-assistant.io/)

Home-Assistant-Integration für ältere Stihl-iMow-Mähroboter (z. B. RMI 422 PC, 522 C, 632 C, 652 PC), basierend auf der Legacy-Cloud-API und der bewährten Logik des [ioBroker.imow](https://github.com/TA2k/ioBroker.imow)-Adapters.

**Voraussetzung:** Home Assistant mit der Plattform **`lawn_mower`** (Core ab ca. 2024.1; mit **2026.4** getestet).

## Installation

### Über HACS (empfohlen)

1. HACS → **Integrationen** → **⋮** → **Benutzerdefinierte Repositorys**
2. Repository-URL: `https://github.com/Flonicar/stihl_imow_ha` — Kategorie **Integration**
3. **Herunterladen** / aktualisieren, Home Assistant **neu starten**
4. **Einstellungen → Geräte & Dienste → Integration hinzufügen** → **STIHL iMOW (Legacy API)**

### Manuell

1. Ordner `custom_components/stihl_imow` aus diesem Repo nach `<config>/custom_components/stihl_imow` kopieren
2. Home Assistant neu starten
3. Integration wie oben hinzufügen (E-Mail + Passwort des **Legacy-/klassischen** iMow-Zugangs, nicht myiMow)

## Einrichtung & Optionen

- Beim ersten Start meldet sich die Integration bei `oauth2.imow.stihl.com` an und liest die Mäher über `app-api-cmd-r-euwe-c8affb.azurewebsites.net` aus.
- **Abfrageintervall:** **Einstellungen → Geräte & Dienste → STIHL iMOW (Legacy API)** → Eintrag wählen → **Konfigurieren**  
  - Bereich **0,5–1440 Minuten** (wie ioBroker `interval`), Standard **5 Minuten**  
  - Nach Speichern wird der Config-Entry **automatisch neu geladen**, das neue Intervall greift sofort.

## Entitäten (pro Mäher)

| Plattform        | Beschreibung |
|------------------|--------------|
| **`lawn_mower`** | Steuer-Entity mit dem **Gerätenamen** aus der API. **Aktivität** leitet sich aus `status.mainState` ab (Mähen, Dock, Fehler, Rückfahrt, …). **Attribute:** u. a. `main_state`, `extra_status` (Fehlercode bei `main_state == 1`), `status_text`, `mower_id`, `external_id`. |
| **`sensor`**     | **Batterie** (%), **Status** (lesbarer Kurztext), **Hauptzustand** (numerischer `mainState`, Diagnose), **Nächste Mähzeit** (Zeitstempel, Diagnose), **Rohdaten JSON** (Diagnose: Zustand = Zeichenanzahl des Payloads). |
| **`device_tracker`** | **Position** — letzte bekannte GPS-Koordinaten (`coordinateLatitude` / `coordinateLongitude`), sofern die API sie liefert. |

### Steuerung (`lawn_mower`)

Die Legacy-API bietet keine 1:1-Abbildung aller App-Tasten; die Integration sendet dieselben Aktionen wie der ioBroker-Adapter:

| Aktion in HA | API / Verhalten |
|--------------|-----------------|
| **Mähen starten** (`lawn_mower.start_mowing`) | `edgeMowing` (Kantenmähen), analog früherem „Start“ beim Vacuum-Adapter. |
| **Zur Station** (`lawn_mower.dock`) | `toDocking` (Heimfahrt), wie in der App. |

Es gibt **kein** separates „Pause“-Kommando auf der Legacy-Schnittstelle in diesem Umfang; ruhende Zustände werden über `mainState` / Aktivität abgebildet.

## Upgrade von Versionen vor 1.1.0

- **Breaking change:** Die Steuer-Entity ist **`lawn_mower`** statt **`vacuum`** (korrekte Geräteklasse in Home Assistant).
- **Automatisch:** Beim Start entfernt die Integration **verwaiste** `vacuum.*`-Entitäten dieses Config-Entries aus der Registry, sofern sie von `stihl_imow` stammen.
- **Manuell prüfen:** Automatisierungen, Dashboards und Szenen von `vacuum.*` auf `lawn_mower.*` umstellen; Dienste **`lawn_mower.start_mowing`** und **`lawn_mower.dock`** verwenden.

## Sensor „Rohdaten JSON“

- Vereinigt Listen- und Detailantwort der API zu einem JSON wie im ioBroker-Umfeld (`.{id}.json`).
- Home Assistant begrenzt die **Summe aller State-Attribute** auf etwa **16 KiB**. Sehr große Antworten werden daher **UTF-8-sicher gekürzt**; bei Bedarf siehst du `raw_json_truncated` und `raw_json_total_chars`.
- Standardmäßig **aktiv**; bei Bedarf in der Entity-Registry deaktivieren.

## Bekannte Besonderheiten des RMI 652 PC

- **Verzögerung:** Befehle über Mobilfunk können bis zu **60 Sekunden** dauern.
- **Heimfahrt:** Die Legacy-API bietet keinen zuverlässigen Cloud-„Hard-Stop“; **Zur Station** (`lawn_mower.dock`) sendet `toDocking` wie die App.
- **User-Agent ist kritisch:** Die API reagiert empfindlich auf abweichende Header. Diese Integration setzt User-Agents nach Vorbild der funktionierenden App-/Adapter-Requests.
- **Login-Sperre:** Bei zu vielen Fehlversuchen kann Stihl den API-Zugang temporär (häufig **15–30 Minuten**) sperren.

## Fehlerbehebung

- **Invalid Auth / 401 im Log:** Nicht in Dauerschleife neu anmelden. **15–30 Minuten** warten, dann erneut prüfen.
- **Login schlägt sofort fehl:** Prüfen, ob die Anmeldung im **alten** Portal klappt und ob Captcha oder zusätzliche Verifizierung ansteht.
- **Keine Position / Sensoren leer:** Manche Felder fehlen je nach Firmware oder Region zeitweise; die Entitäten werden trotzdem angelegt und aktualisieren sich, sobald Daten da sind.
- **Konfigurieren (Optionen) öffnet nicht:** Ab **v1.1.4** ist der Options-Flow mit **Home Assistant 2026.4+** kompatibel (kein manuelles Setzen von `config_entry` mehr). Bei älterem Integrationsstand aktualisieren.
- **Polling:** Zu aggressives Abfragen erhöht das Risiko von Sperren und instabiler Authentifizierung — Intervall lieber konservativ wählen.

## Diagnose & Logs

In der `configuration.yaml`:

```yaml
logger:
  default: info
  logs:
    custom_components.stihl_imow: debug
```

**Typische Log-Muster**

- **Falsche Zugangsdaten**  
  z. B. `Authentication failed with status 401: {"error":"invalid_grant"}`  
  → E-Mail/Passwort im Legacy-Portal prüfen.

- **Temporäre Sperre**  
  z. B. `GET /mowers/ returned 403` oder `401` ohne erwartetes JSON  
  → Kurz keine weiteren Login-/Polling-Versuche (siehe oben).

- **Portal / Captcha**  
  HTML oder Redirect-Schleifen beim Login  
  → Einmal manuell im Legacy-Portal anmelden (Captcha, AGB), danach Integration erneut testen.

## Pro-Tipp (RMI 652 PC)

- Das C-Modul kann im Docking-Betrieb in einen stromsparenden „Schlafmodus“ gehen.
- Ein scheinbar eingefrorener Status in Home Assistant ist oft **kein** reines Integrationsproblem — der Mäher meldet sich wieder, wenn ein geplanter Einsatz startet oder das Gerät geweckt wird.

## Technische Hinweise

| Thema | Details |
|-------|---------|
| API-Basis | `https://app-api-cmd-r-euwe-c8affb.azurewebsites.net` |
| Legacy-Login | `oauth2.imow.stihl.com` (nicht myiMow) |
| HTTP-Client | `aiohttp` (asynchron); optional robuster DNS über `TCPConnector`/`ThreadedResolver` statt Standard-Resolver (siehe Changelog v1.0.4) |
| API-Aufrufe | `GET /mowers/` (Liste), `GET /mowers/{id}/` (Detail) — wichtige Felder u. a. `status.chargeLevel`, `status.mainState`, `status.extraStatus`, `status.online`, `status.lastSeenDate`, Koordinaten, `externalId`, … |
| Mapping | ioBroker legt JSON flach ab (`json2iob`); diese Integration mappt die wichtigsten Werte auf die oben genannten HA-Entitäten. |

## Changelog

Ausführliche Versionsnotizen: [`CHANGELOG.md`](CHANGELOG.md).
