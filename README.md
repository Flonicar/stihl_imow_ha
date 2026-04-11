# Stihl iMow Legacy für Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
![Version](https://img.shields.io/badge/version-1.1.3-blue.svg)
[![Community Forum](https://img.shields.io/badge/community-forum-brightgreen.svg)](https://community.home-assistant.io/)

Eine Home Assistant Integration für ältere Stihl iMow Mähroboter (RMI 422 PC, 522 C, 632 C, 652 PC), basierend auf der bewährten Logik des ioBroker.imow Adapters.

## Installation
1. Kopiere den Ordner `stihl_imow` in deinen `custom_components` Ordner.
2. Starte Home Assistant neu.
3. Gehe zu **Einstellungen > Geraete & Dienste > Integration hinzufuegen** und suche nach **Stihl iMOW (Legacy API)**.

## Bekannte Besonderheiten des RMI 652 PC
- **Verzoegerung:** Befehle ueber Mobilfunk koennen bis zu 60 Sekunden dauern.
- **Heimfahrt:** Die Legacy-API bietet keinen zuverlaessigen Cloud-Hard-Stop; der Dienst **Zur Station fahren** (`lawn_mower.dock`) sendet `toDocking` wie die App.
- **User-Agent ist kritisch:** Die API reagiert empfindlich auf abweichende Header. Diese Integration setzt den User-Agent explizit nach Vorbild der funktionierenden App-/Adapter-Requests.
- **Login-Sperre:** Bei zu vielen Fehlversuchen kann Stihl den API-Zugang temporaer (haeufig 15-30 Minuten) sperren.

## Fehlerbehebung
- **Invalid Auth / 401 im Log:** Nicht 20-mal neu starten. Erst 15-30 Minuten warten und dann erneut pruefen.
- **Login schlaegt sofort fehl:** Pruefe, ob du dich im alten Portal anmelden kannst und ob dort ggf. Captcha/zus. Verifizierung ansteht.
- **Keine Position / Sensoren leer:** Manche Felder fehlen je nach Firmware/Region zeitweise; die Entitaeten werden dennoch angelegt und aktualisiert.
- **Polling-Intervall:** Standard 5 Minuten. Unter **Einstellungen → Geraete & Dienste → STIHL iMOW → Konfigurieren** einstellbar (0,5–1440 Minuten, wie ioBroker). Zu aggressives Polling erhoeht das Risiko fuer Sperren und instabile Authentifizierung.

## Diagnose & Logs
Falls die Integration nicht wie erwartet funktioniert, aktiviere das Logging in deiner `configuration.yaml`:

```yaml
logger:
  default: info
  logs:
    custom_components.stihl_imow: debug
```

Log-Muster erkennen:

- **Echte Fehlermeldung (falsche Credentials)**  
  Beispiel: `DEBUG: Authentication failed with status 401: {"error":"invalid_grant"}`  
  Bedeutung: E-Mail oder Passwort sind sehr wahrscheinlich falsch. Bitte zuerst im Web-Portal pruefen.

- **Temporäre Sperre (Rate Limiting / Anti-Bot)**  
  Beispiel: `DEBUG: GET /mowers/ returned 403 Forbidden` oder `401` ohne JSON-Inhalt.  
  Bedeutung: Stihl hat die Anfragen temporaer geblockt (haeufig 15-30 Minuten).  
  Aktion: Integration deaktivieren, 30 Minuten keine Login-/Polling-Versuche starten.

- **Portal-Abfrage (Captcha / Zustimmung erforderlich)**  
  Beispiel: Redirect-Schleife oder HTML-Inhalt statt JSON beim Login.  
  Bedeutung: Im Portal ist wahrscheinlich eine manuelle Aktion noetig (Captcha, ggf. neue AGB).  
  Aktion: Einmal manuell im Legacy-Portal anmelden, danach die Integration erneut testen.

## Pro-Tipp fuer RMI 652 PC
- Das C-Modul kann im Docking-Betrieb in einen stromsparenden "Schlafmodus" gehen.
- Ein scheinbar eingefrorener Status in Home Assistant ist dann oft kein Code-Problem.
- Der Mower meldet wieder aktiv Daten, sobald ein geplanter Maehvorgang startet oder das Geraet manuell geweckt wird.

## Technische Hinweise
- API-Basis: `app-api-cmd-r-euwe-c8affb.azurewebsites.net`
- Legacy-Login: `oauth2.imow.stihl.com` (nicht myiMow)
- HTTP-Client: `aiohttp` (asynchron)
- Rohdaten wie im [ioBroker.imow](https://github.com/TA2k/ioBroker.imow): `GET /mowers/` (Liste), `GET /mowers/{id}/` (Detail). Wichtige Felder im Detail u. a. `status.chargeLevel`, `status.mainState`, `status.extraStatus` (Fehlerdetail), `status.online`, `status.lastSeenDate`, `coordinateLatitude`, `coordinateLongitude`, `externalId`, `smartLogic`, … — ioBroker legt das volle JSON flach ab (`json2iob`); diese Integration mappt die wichtigsten Werte auf HA-Entities.
- Diagnose-Sensor **Rohdaten JSON:** Zustand = Zeichenanzahl; Attribut `raw_json` = merged JSON (wie ioBroker `.{id}.json`). Home Assistant erlaubt nur **~16 KiB** fuer alle Attribute zusammen — laengere Antworten werden gekappt (`raw_json_truncated`, `raw_json_total_chars`).
