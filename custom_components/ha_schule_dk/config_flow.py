"""Config flow for the schule.dk integration."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import ConfigFlowResult
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import (
    SchuleDkApi,
    SchuleDkApiError,
    SchuleDkAuthError,
    SchuleDkTwoFactorError,
    async_fetch_schools,
)
from .const import (
    CONF_BASE_URL,
    CONF_CHILDREN,
    CONF_PASSWORD,
    CONF_SCHOOL_NAME,
    CONF_USERNAME,
    DEFAULT_BASE_URL,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


def build_children(
    selected_ids: list[str],
    available: list[dict[str, str]],
    existing: dict[str, str] | None = None,
) -> dict[str, str]:
    """Build the children dict (key -> child ID) from the selected IDs."""
    names = {child["id"]: child["name"] for child in available}
    children: dict[str, str] = {}
    # Keep the keys of configured children so the sensor IDs do not change.
    for key, child_id in (existing or {}).items():
        if child_id in selected_ids and child_id not in children.values():
            children[key] = child_id
    for child_id in selected_ids:
        if child_id in children.values():
            continue
        base = "_".join(names.get(child_id, child_id).split()).lower()
        if not base:
            base = child_id
        key = base
        counter = 2
        while key in children:
            key = f"{base}_{counter}"
            counter += 1
        children[key] = child_id
    return children


class SchuleDkConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the configuration of the integration."""

    VERSION = 1

    def __init__(self) -> None:
        self._user_data: dict[str, str] = {}
        self._children: list[dict[str, str]] = []

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Select the school and ask for the login data."""
        errors: dict[str, str] = {}

        try:
            schools = await async_fetch_schools(
                async_get_clientsession(self.hass)
            )
        except SchuleDkApiError:
            return self.async_show_form(
                step_id="user",
                data_schema=vol.Schema({}),
                errors={"base": "cannot_load_schools"},
            )

        school_options = {
            school["url"]: (
                f"{school['name']} ({school['ort']})"
                if school["ort"]
                else school["name"]
            )
            for school in schools
        }
        school_names = {school["url"]: school["name"] for school in schools}

        if user_input:
            base_url = user_input.get(CONF_BASE_URL, "")
            username = user_input.get(CONF_USERNAME, "").strip()
            password = user_input.get(CONF_PASSWORD, "")

            if base_url not in school_options:
                errors[CONF_BASE_URL] = "invalid_school"
            else:
                api = SchuleDkApi(
                    async_get_clientsession(self.hass),
                    base_url,
                    username,
                    password,
                )
                try:
                    token = await api.async_login()
                except SchuleDkTwoFactorError:
                    errors["base"] = "two_factor"
                except SchuleDkAuthError:
                    errors["base"] = "invalid_auth"
                except SchuleDkApiError:
                    errors["base"] = "cannot_connect"
                else:
                    try:
                        children = await api.async_get_children(token)
                    except SchuleDkAuthError:
                        errors["base"] = "invalid_auth"
                    except SchuleDkApiError:
                        errors["base"] = "cannot_load_children"
                    else:
                        if not children:
                            errors["base"] = "no_children_found"
                        else:
                            await self.async_set_unique_id(
                                f"{base_url}|{username.lower()}"
                            )
                            self._abort_if_unique_id_configured()
                            self._user_data = {
                                CONF_BASE_URL: base_url,
                                CONF_USERNAME: username,
                                CONF_PASSWORD: password,
                                CONF_SCHOOL_NAME: school_names.get(base_url, ""),
                            }
                            self._children = children
                            return await self.async_step_children()

        defaults = user_input or {}
        default_url = defaults.get(CONF_BASE_URL)
        if default_url not in school_options:
            default_url = (
                DEFAULT_BASE_URL
                if DEFAULT_BASE_URL in school_options
                else next(iter(school_options))
            )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_BASE_URL, default=default_url): vol.In(
                        school_options
                    ),
                    vol.Required(
                        CONF_USERNAME,
                        default=defaults.get(CONF_USERNAME, ""),
                    ): str,
                    vol.Required(CONF_PASSWORD): str,
                }
            ),
            errors=errors,
        )

    async def async_step_children(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user pick the children to add."""
        errors: dict[str, str] = {}
        options = {child["id"]: child["name"] for child in self._children}
        default_selected = list(options)

        if user_input is not None:
            selected = user_input.get(CONF_CHILDREN, [])
            default_selected = selected
            if not selected:
                errors[CONF_CHILDREN] = "no_children"
            else:
                return self.async_create_entry(
                    title=f"schule.dk ({self._user_data[CONF_USERNAME]})",
                    data={
                        **self._user_data,
                        CONF_CHILDREN: build_children(selected, self._children),
                    },
                )

        return self.async_show_form(
            step_id="children",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_CHILDREN, default=default_selected
                    ): cv.multi_select(options)
                }
            ),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Start the reauthentication."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for new login data after an authentication error."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            username = user_input[CONF_USERNAME].strip()
            password = user_input[CONF_PASSWORD]
            api = SchuleDkApi(
                async_get_clientsession(self.hass),
                entry.data[CONF_BASE_URL],
                username,
                password,
            )
            try:
                await api.async_login()
            except SchuleDkTwoFactorError:
                errors["base"] = "two_factor"
            except SchuleDkAuthError:
                errors["base"] = "invalid_auth"
            except SchuleDkApiError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates={
                        CONF_USERNAME: username,
                        CONF_PASSWORD: password,
                    },
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_USERNAME,
                        default=entry.data.get(CONF_USERNAME, ""),
                    ): str,
                    vol.Required(CONF_PASSWORD): str,
                }
            ),
            errors=errors,
        )

    @staticmethod
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> SchuleDkOptionsFlow:
        """Return the options flow."""
        return SchuleDkOptionsFlow()


class SchuleDkOptionsFlow(config_entries.OptionsFlow):
    """Allow editing the children of an existing entry."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pick the children to add."""
        entry = self.config_entry
        errors: dict[str, str] = {}
        children: dict[str, str] = entry.options.get(
            CONF_CHILDREN, entry.data[CONF_CHILDREN]
        )
        api = SchuleDkApi(
            async_get_clientsession(self.hass),
            entry.data[CONF_BASE_URL],
            entry.data[CONF_USERNAME],
            entry.data[CONF_PASSWORD],
        )
        available: list[dict[str, str]] | None
        try:
            token = await api.async_login()
            available = await api.async_get_children(token)
        except SchuleDkTwoFactorError:
            errors["base"] = "two_factor"
            available = None
        except SchuleDkAuthError:
            errors["base"] = "invalid_auth"
            available = None
        except SchuleDkApiError:
            errors["base"] = "cannot_load_children"
            available = None
        else:
            if not available:
                errors["base"] = "no_children_found"
                available = None

        if available is None:
            return self.async_show_form(
                step_id="init",
                data_schema=vol.Schema({}),
                errors=errors,
            )

        options = {child["id"]: child["name"] for child in available}
        default_selected = [
            child_id for child_id in children.values() if child_id in options
        ]
        if not default_selected:
            default_selected = list(options)

        if user_input is not None:
            selected = user_input.get(CONF_CHILDREN, [])
            default_selected = selected
            if not selected:
                errors[CONF_CHILDREN] = "no_children"
            else:
                return self.async_create_entry(
                    data={
                        CONF_CHILDREN: build_children(
                            selected, available, children
                        )
                    }
                )

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_CHILDREN, default=default_selected
                    ): cv.multi_select(options)
                }
            ),
            errors=errors,
        )
