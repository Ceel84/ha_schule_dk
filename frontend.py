"""Serve the dashboard card and load it in the Home Assistant frontend."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

from .const import CARD_STATIC_PATH, CARD_URL_PATH, DOMAIN

_LOGGER = logging.getLogger(__name__)

_DATA_CARD_REGISTERED = f"{DOMAIN}_card_registered"
_FRONTEND_DIR = Path(__file__).parent / "frontend"
_CARD_FILE = _FRONTEND_DIR / "schule-dk-plan-card.js"


def _read_version() -> str:
    """Return the integration version from manifest.json."""
    try:
        manifest = json.loads(
            (Path(__file__).parent / "manifest.json").read_text(encoding="utf-8")
        )
        return str(manifest.get("version", "0"))
    except (OSError, ValueError):
        return "0"


async def async_register_card(hass: HomeAssistant) -> None:
    """Serve the card file and add it to the frontend modules."""
    if hass.data.get(_DATA_CARD_REGISTERED):
        return
    hass.data[_DATA_CARD_REGISTERED] = True

    if not await hass.async_add_executor_job(_CARD_FILE.is_file):
        _LOGGER.warning("Dashboard-Karte nicht gefunden: %s", _CARD_FILE)
        return

    try:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(CARD_STATIC_PATH, str(_FRONTEND_DIR), False)]
        )
    except RuntimeError:
        _LOGGER.debug("Statischer Pfad bereits registriert: %s", CARD_STATIC_PATH)

    add_extra_js_url(hass, f"{CARD_URL_PATH}?v={_read_version()}")
    _LOGGER.debug("Dashboard-Karte geladen: %s", CARD_URL_PATH)
