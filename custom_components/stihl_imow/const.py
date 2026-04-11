"""Konstanten fuer die STIHL iMOW Legacy Integration."""

from datetime import timedelta

DOMAIN = "stihl_imow"

# HA begrenzt alle State-Attribute zusammen auf ~16384 Byte (JSON). Darunter bleiben.
RAW_JSON_MAX_ATTRIBUTE_BYTES = 15500

PLATFORMS = ["sensor", "lawn_mower", "device_tracker"]

# Hauptzustaende status["mainState"] (Legacy), Kurztexte wie im STIHL-/imow-webapi-Kontext.
# Bei mainState==1 steht die Fehlerart in status["extraStatus"] (sehr viele Codes moeglich).
LEGACY_MAIN_STATE_TEXT: dict[int, str] = {
    0: "Ruhezustand",
    1: "Fehler",
    2: "Ruhezustand",
    3: "Ruhezustand",
    4: "Ruhezustand",
    5: "Am Mähen",
    6: "Im Dock",
    7: "Laden",
    8: "Ruhezustand",
    9: "Ruhezustand",
    10: "Ruhezustand",
    11: "Unterwegs",
    12: "Ruhezustand",
    13: "Ruhezustand",
    14: "Ruhezustand",
}

CONF_EMAIL = "email"
CONF_POLL_INTERVAL = "poll_interval"

# Abfrageintervall in Minuten (wie ioBroker-Adapter, Minimum 0.5).
MIN_POLL_INTERVAL_MINUTES = 0.5
MAX_POLL_INTERVAL_MINUTES = 1440.0
DEFAULT_POLL_INTERVAL_MINUTES = 5.0
DEFAULT_POLL_INTERVAL = timedelta(minutes=DEFAULT_POLL_INTERVAL_MINUTES)

OAUTH_AUTHORIZATION_URL = (
    "https://oauth2.imow.stihl.com/authorization/"
    "?response_type=token"
    "&client_id=59714950-DD44-45E0-8A2F-6A93504A3C89"
    "&state=9185387873156676264"
    "&redirect_uri=stihl-imow-ios://"
)
OAUTH_AUTHENTICATE_URL = "https://oauth2.imow.stihl.com/authentication/authenticate/?lang=de"

API_BASE_URL = "https://app-api-cmd-r-euwe-c8affb.azurewebsites.net"

LEGACY_APP_USER_AGENT = "iMOW%C2%AE/3.0 CFNetwork/1240.0.4 Darwin/20.6.0"
LEGACY_LOGIN_USER_AGENT = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 14_8 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148"
)

LEGACY_HEADERS = {
    "accept": "*/*",
    "content-type": "application/json",
    "user-agent": LEGACY_APP_USER_AGENT,
    "accept-language": "de-de",
}

LOGIN_HEADERS = {
    "host": "oauth2.imow.stihl.com",
    "user-agent": LEGACY_LOGIN_USER_AGENT,
    "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "accept-language": "de",
}
