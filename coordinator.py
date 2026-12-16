"""Data update coordinator for the schule.dk integration."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigEntryAuthFailed
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import SchuleDkApi, SchuleDkApiError, SchuleDkAuthError
from .const import DOMAIN, SCAN_INTERVAL
from .plan import build_rows

_LOGGER = logging.getLogger(__name__)

# Offset 0 is the current week, offset 1 is the next week (same as the portal).
WEEK_OFFSETS: dict[str, int] = {"current": 0, "next": 1}

# coordinator.data maps child key -> {"current": week, "next": week}
# and each week is {"rows": rows list, "last_update": datetime}
SchuleDkData = dict[str, dict[str, dict[str, Any]]]


class SchuleDkCoordinator(DataUpdateCoordinator[SchuleDkData]):
    """Fetch the plans for all children once per hour."""

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        api: SchuleDkApi,
        children: dict[str, str],
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN} ({config_entry.title})",
            update_interval=SCAN_INTERVAL,
            config_entry=config_entry,
        )
        self.api = api
        self.children = children

    async def _async_update_data(self) -> SchuleDkData:
        previous: SchuleDkData = self.data or {}

        try:
            token = await self.api.async_login()
        except SchuleDkAuthError as err:
            raise ConfigEntryAuthFailed(
                f"Anmeldung bei schule.dk fehlgeschlagen: {err}"
            ) from err
        except SchuleDkApiError as err:
            raise UpdateFailed(
                f"Login bei schule.dk fehlgeschlagen: {err}"
            ) from err

        try:
            intervals = await self.api.async_get_intervals(token)
        except SchuleDkAuthError as err:
            raise ConfigEntryAuthFailed(
                f"Anmeldung bei schule.dk fehlgeschlagen: {err}"
            ) from err
        except SchuleDkApiError as err:
            raise UpdateFailed(
                f"Stundenzeiten konnten nicht geladen werden: {err}"
            ) from err

        data: SchuleDkData = {}
        failed: list[str] = []
        updated_any = False
        now = dt_util.now()

        for child_name, child_id in self.children.items():
            previous_child = previous.get(child_name, {})
            child_data: dict[str, dict[str, Any]] = dict(previous_child)
            for week_key, offset in WEEK_OFFSETS.items():
                try:
                    plan = await self.api.async_get_plan(
                        token, child_id, offset
                    )
                except SchuleDkAuthError as err:
                    raise ConfigEntryAuthFailed(
                        f"Anmeldung bei schule.dk fehlgeschlagen: {err}"
                    ) from err
                except SchuleDkApiError as err:
                    _LOGGER.warning(
                        "Stundenplan (%s) für %s konnte nicht geladen werden: %s",
                        week_key,
                        child_name,
                        err,
                    )
                    failed.append(child_name)
                    continue

                child_data[week_key] = {
                    "rows": build_rows(plan, intervals),
                    "last_update": now,
                }
                updated_any = True

            if child_data:
                data[child_name] = child_data

        if not updated_any:
            raise UpdateFailed(
                "Stundenplan konnte für kein Kind geladen werden: "
                + ", ".join(failed)
            )

        return data
