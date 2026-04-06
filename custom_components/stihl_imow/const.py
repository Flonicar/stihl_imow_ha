"""Konstanten fuer die STIHL iMOW Legacy Integration."""

from datetime import timedelta

DOMAIN = "stihl_imow"

PLATFORMS = ["sensor", "vacuum", "device_tracker"]

CONF_EMAIL = "email"

DEFAULT_POLL_INTERVAL = timedelta(minutes=5)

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
