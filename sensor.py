"""Sensor platform for the schule.dk integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    CONF_BASE_URL,
    CONF_CHILDREN,
    CONF_SCHOOL_NAME,
    DOMAIN,
    STATE_UPDATED,
)
from .coordinator import SchuleDkCoordinator
from . import SchuleDkConfigEntry

WEEK_KEYS: tuple[str, ...] = ("current", "next")
WEEK_LABELS: dict[str, str] = {
    "current": "Aktuelle Woche",
    "next": "Nächste Woche",
}


def child_display_name(child_key: str) -> str:
    """Return the display name of a child from its config key."""
    return child_key.replace("_", " ").title()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SchuleDkConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Create one sensor per child and week."""
    coordinator = entry.runtime_data
    children: dict[str, str] = entry.options.get(
        CONF_CHILDREN, entry.data[CONF_CHILDREN]
    )
    school_name = entry.data.get(CONF_SCHOOL_NAME) or DOMAIN
    async_add_entities(
        SchuleDkPlanSensor(
            entry,
            coordinator,
            child_name,
            child_id,
            school_name,
            week_key,
        )
        for child_name, child_id in children.items()
        for week_key in WEEK_KEYS
    )


class SchuleDkPlanSensor(CoordinatorEntity[SchuleDkCoordinator], SensorEntity):
    """Substitution plan of one child for one week."""

    _attr_icon = "mdi:calendar-clock"

    def __init__(
        self,
        entry: SchuleDkConfigEntry,
        coordinator: SchuleDkCoordinator,
        child_name: str,
        child_id: str,
        school_name: str,
        week_key: str = "current",
    ) -> None:
        super().__init__(coordinator)
        self._child_name = child_name
        self._child_id = child_id
        self._school_name = school_name
        self._week_key = week_key
        self._display_name = child_display_name(child_name)
        week_label = WEEK_LABELS.get(week_key, WEEK_LABELS["current"])
        self._attr_name = f"Stundenplan {self._display_name} ({week_label})"
        unique_id = f"{entry.entry_id}_{child_name}"
        if week_key == "next":
            unique_id = f"{unique_id}_next"
        self._attr_unique_id = unique_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="schule.dk",
            manufacturer="schule.dk",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=entry.data[CONF_BASE_URL],
        )

    @property
    def _week_data(self) -> dict[str, Any] | None:
        if not self.coordinator.data:
            return None
        child_data = self.coordinator.data.get(self._child_name)
        if not child_data:
            return None
        return child_data.get(self._week_key)

    @property
    def available(self) -> bool:
        return super().available and self._week_data is not None

    @property
    def native_value(self) -> str | None:
        return STATE_UPDATED if self._week_data else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        week_data = self._week_data
        if not week_data:
            return None
        last_update = week_data.get("last_update")
        return {
            "kind": self._display_name,
            "schule": self._school_name,
            "rows": week_data.get("rows", []),
            "last_update": (
                last_update.strftime("%Y-%m-%d %H:%M:%S.%f")
                if last_update
                else None
            ),
        }
