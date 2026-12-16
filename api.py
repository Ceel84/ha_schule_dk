"""API client for schule.dk."""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp

from .const import REQUEST_TIMEOUT_SECONDS, SCHOOLS_URL


class SchuleDkApiError(Exception):
    """Base error for the schule.dk API."""


class SchuleDkAuthError(SchuleDkApiError):
    """Authentication with schule.dk failed."""


class SchuleDkTwoFactorError(SchuleDkAuthError):
    """The account requires a two-factor login."""


class SchuleDkConnectionError(SchuleDkApiError):
    """Connection to schule.dk failed."""


async def async_fetch_schools(
    session: aiohttp.ClientSession,
) -> list[dict[str, str]]:
    """Return the schools of the portal (dk_version 2) as id/name/ort/url."""
    timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_SECONDS)
    try:
        async with session.get(SCHOOLS_URL, timeout=timeout) as response:
            if response.status != 200:
                raise SchuleDkApiError(
                    f"Schulliste konnte nicht geladen werden (Status {response.status})"
                )
            data = await response.json(content_type=None)
    except aiohttp.ClientError as err:
        raise SchuleDkConnectionError(str(err)) from err
    except (TimeoutError, asyncio.TimeoutError) as err:
        raise SchuleDkConnectionError(
            "Zeitüberschreitung beim Laden der Schulliste"
        ) from err
    except ValueError as err:
        raise SchuleDkApiError("Schulliste ist kein JSON") from err

    if not isinstance(data, list):
        raise SchuleDkApiError("Unerwartete Schulliste")

    schools: list[dict[str, str]] = []
    for item in data:
        if not isinstance(item, dict) or item.get("dk_version") != "2":
            continue
        url = item.get("backend_url")
        name = item.get("name")
        if not isinstance(url, str) or not url or not isinstance(name, str) or not name:
            continue
        schools.append(
            {
                "id": str(item.get("id") or ""),
                "name": name,
                "ort": str(item.get("ort") or ""),
                "url": url.rstrip("/"),
            }
        )
    if not schools:
        raise SchuleDkApiError("Keine Schulen in der Schulliste gefunden")
    schools.sort(key=lambda school: school["name"].lower())
    return schools


class SchuleDkApi:
    """Handle the requests to schule.dk."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        base_url: str,
        username: str,
        password: str,
    ) -> None:
        self._session = session
        self._base_url = base_url.rstrip("/")
        self._username = username
        self._password = password
        self._timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_SECONDS)

    async def async_login(self) -> str:
        """Log in and return the access token (JWT)."""
        url = f"{self._base_url}/auth/authenticate"
        payload = {
            "username": self._username,
            "password": self._password,
            "angemeldetBleiben": True,
        }
        try:
            async with self._session.post(
                url,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=self._timeout,
            ) as response:
                if response.status == 429:
                    raise SchuleDkApiError(
                        "Zu viele Anfragen an schule.dk. Bitte später erneut versuchen"
                    )
                if response.status in (400, 401, 403):
                    detail = ""
                    try:
                        body = await response.json(content_type=None)
                    except ValueError:
                        body = None
                    if isinstance(body, dict):
                        detail = body.get("detail") or body.get("code") or ""
                    message = f"Anmeldung abgelehnt (Status {response.status})"
                    if detail:
                        message = f"{message}: {detail}"
                    raise SchuleDkAuthError(message)
                if response.status != 200:
                    raise SchuleDkApiError(
                        f"Login fehlgeschlagen (Status {response.status})"
                    )
                try:
                    result = await response.json(content_type=None)
                except ValueError as err:
                    raise SchuleDkApiError(
                        "Login-Antwort ist kein JSON"
                    ) from err
        except aiohttp.ClientError as err:
            raise SchuleDkConnectionError(str(err)) from err
        except (TimeoutError, asyncio.TimeoutError) as err:
            raise SchuleDkConnectionError("Zeitüberschreitung beim Login") from err

        if not isinstance(result, dict):
            raise SchuleDkApiError("Unerwartete Login-Antwort")

        if result.get("requires2FA"):
            raise SchuleDkTwoFactorError(
                "Für dieses Konto ist eine Zwei-Faktor-Anmeldung aktiv"
            )

        token: Any = (
            result.get("jwt")
            or result.get("token")
            or result.get("accessToken")
        )
        data = result.get("data")
        if not token and isinstance(data, dict):
            token = data.get("jwt") or data.get("token") or data.get("accessToken")

        if not isinstance(token, str) or not token:
            raise SchuleDkApiError("Kein Token in der Login-Antwort gefunden")
        return token

    async def async_get_children(self, token: str) -> list[dict[str, str]]:
        """Return the children of the logged-in parent account."""
        url = f"{self._base_url}/personal/me/kinder"
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
        try:
            async with self._session.get(
                url,
                headers=headers,
                timeout=self._timeout,
            ) as response:
                if response.status == 401:
                    raise SchuleDkAuthError(
                        f"Zugriff abgelehnt (Status {response.status})"
                    )
                if response.status != 200:
                    raise SchuleDkApiError(
                        "Kinder konnten nicht geladen werden "
                        f"(Status {response.status})"
                    )
                try:
                    result = await response.json(content_type=None)
                except ValueError as err:
                    raise SchuleDkApiError(
                        "Kinder-Antwort ist kein JSON"
                    ) from err
        except aiohttp.ClientError as err:
            raise SchuleDkConnectionError(str(err)) from err
        except (TimeoutError, asyncio.TimeoutError) as err:
            raise SchuleDkConnectionError(
                "Zeitüberschreitung beim Laden der Kinder"
            ) from err

        if not isinstance(result, list):
            raise SchuleDkApiError("Unerwartete Antwort für die Kinder")

        children: list[dict[str, str]] = []
        seen: set[str] = set()
        for item in result:
            if not isinstance(item, dict):
                continue
            child = (
                item["kind"]
                if isinstance(item.get("kind"), dict)
                else item
            )
            raw_id = child.get("id")
            if raw_id is None or isinstance(raw_id, bool):
                continue
            child_id = str(raw_id).strip()
            if not child_id or child_id in seen:
                continue
            vorname = str(child.get("vorname") or "").strip()
            nachname = str(child.get("nachname") or "").strip()
            name = " ".join(part for part in (vorname, nachname) if part)
            if not name:
                name = str(
                    child.get("displayName") or child.get("username") or ""
                ).strip()
            if not name:
                name = f"Kind {child_id}"
            seen.add(child_id)
            children.append({"id": child_id, "name": name})
        return children

    async def async_get_intervals(self, token: str) -> list[dict[str, Any]]:
        """Return the lesson intervals (times) of the school."""
        url = f"{self._base_url}/intervalle"
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
        try:
            async with self._session.get(
                url,
                headers=headers,
                timeout=self._timeout,
            ) as response:
                if response.status in (401, 403):
                    raise SchuleDkAuthError(
                        f"Zugriff abgelehnt (Status {response.status})"
                    )
                if response.status != 200:
                    raise SchuleDkApiError(
                        "Stundenzeiten konnten nicht geladen werden "
                        f"(Status {response.status})"
                    )
                try:
                    result = await response.json(content_type=None)
                except ValueError as err:
                    raise SchuleDkApiError(
                        "Stundenzeiten-Antwort ist kein JSON"
                    ) from err
        except aiohttp.ClientError as err:
            raise SchuleDkConnectionError(str(err)) from err
        except (TimeoutError, asyncio.TimeoutError) as err:
            raise SchuleDkConnectionError(
                "Zeitüberschreitung beim Laden der Stundenzeiten"
            ) from err

        if not isinstance(result, list):
            raise SchuleDkApiError("Unerwartete Antwort für die Stundenzeiten")
        return [item for item in result if isinstance(item, dict)]

    async def async_get_plan(
        self, token: str, child_id: str, offset: int = 0
    ) -> Any:
        """Return the substitution plan for one child.

        offset 0 is the current week, offset 1 is the next week.
        """
        url = f"{self._base_url}/personal/module/plan/vertretungsplan"
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
        params = {"kind": child_id, "offset": offset}
        try:
            async with self._session.get(
                url,
                headers=headers,
                params=params,
                timeout=self._timeout,
            ) as response:
                if response.status in (401, 403):
                    raise SchuleDkAuthError(
                        f"Zugriff abgelehnt (Status {response.status})"
                    )
                if response.status != 200:
                    raise SchuleDkApiError(
                        f"Stundenplan konnte nicht geladen werden "
                        f"(Status {response.status})"
                    )
                try:
                    return await response.json(content_type=None)
                except ValueError as err:
                    raise SchuleDkApiError(
                        "Stundenplan-Antwort ist kein JSON"
                    ) from err
        except aiohttp.ClientError as err:
            raise SchuleDkConnectionError(str(err)) from err
        except (TimeoutError, asyncio.TimeoutError) as err:
            raise SchuleDkConnectionError(
                "Zeitüberschreitung beim Laden des Stundenplans"
            ) from err
