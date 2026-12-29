"""Vemer integration constants."""

from datetime import timedelta
from enum import IntEnum

DOMAIN = "vemer"
BASE_URL = "https://ws.vemer.it"
REQUEST_TIMEOUT = 30
SCAN_INTERVAL = timedelta(seconds=60)
MIN_TEMP = 5
MAX_TEMP = 35

WIFI_FIELD = "WiFiFieldStrength"

# It syncs about once an hour, but Vemer flags it as late after just 30 minutes.
OFFLINE_AFTER = timedelta(hours=3)

APP_PAUSE = timedelta(minutes=15)

STATUS_OK = 0
STATUS_INVALID_SESSION = 11


class Mode(IntEnum):
    """Values of cdStato*."""

    PROGRAM = 1
    MANUAL = 2
    OFF = 3
