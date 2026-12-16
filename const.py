"""Constants for the schule.dk integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "ha_schule_dk"
DEFAULT_BASE_URL = "https://alstergym.schule.dk"
SCHOOLS_URL = "https://schulen.schule.dk/schulen"

# The script ran every hour ("cron(0 * * * *)").
SCAN_INTERVAL = timedelta(hours=1)
REQUEST_TIMEOUT_SECONDS = 30

CONF_BASE_URL = "base_url"
CONF_SCHOOL_NAME = "school_name"
CONF_USERNAME = "username"
CONF_PASSWORD = "password"
CONF_CHILDREN = "children"

STATE_UPDATED = "aktualisiert"

# Dashboard card served by the integration.
CARD_STATIC_PATH = f"/{DOMAIN}/frontend"
CARD_URL_PATH = f"{CARD_STATIC_PATH}/schule-dk-plan-card.js"
