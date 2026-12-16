"""The schule.dk integration."""

from __future__ import annotations

from typing import TypeAlias

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SchuleDkApi, SchuleDkApiError, async_fetch_schools
from .const import (
    CONF_BASE_URL,
    CONF_CHILDREN,
    CONF_PASSWORD,
    CONF_SCHOOL_NAME,
    CONF_USERNAME,
)
from .coordinator import SchuleDkCoordinator
from .frontend import async_register_card

PLATFORMS: list[Platform] = [Platform.SENSOR]

SchuleDkConfigEntry: TypeAlias = ConfigEntry[SchuleDkCoordinator]


async def async_setup_entry(
    hass: HomeAssistant, entry: SchuleDkConfigEntry
) -> bool:
    """Set up schule.dk from a config entry."""
    session = async_get_clientsession(hass)
    if not entry.data.get(CONF_SCHOOL_NAME):
        try:
            schools = await async_fetch_schools(session)
        except SchuleDkApiError:
            schools = []
        base_url = str(entry.data[CONF_BASE_URL]).rstrip("/")
        for school in schools:
            if school["url"].rstrip("/") == base_url:
                hass.config_entries.async_update_entry(
                    entry,
                    data={**entry.data, CONF_SCHOOL_NAME: school["name"]},
                )
                break
    await async_register_card(hass)
    api = SchuleDkApi(
        session,
        entry.data[CONF_BASE_URL],
        entry.data[CONF_USERNAME],
        entry.data[CONF_PASSWORD],
    )
    children: dict[str, str] = entry.options.get(
        CONF_CHILDREN, entry.data[CONF_CHILDREN]
    )
    coordinator = SchuleDkCoordinator(hass, entry, api, children)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: SchuleDkConfigEntry
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_reload_entry(
    hass: HomeAssistant, entry: SchuleDkConfigEntry
) -> None:
    """Reload the entry after the options changed."""
    await hass.config_entries.async_reload(entry.entry_id)
