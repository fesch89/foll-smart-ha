"""Client for the (undocumented) Foll smart dashboard API."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

import aiohttp

from .const import BASE_URL

USER_AGENT = "HomeAssistant-FollSmart/0.1"


class FollSmartError(Exception):
    """Request failed or the API returned an error."""


class FollSmartClient:
    """Fetch widget data for one use case."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def async_get_widget(self, path: str, usecase_id: str) -> dict[str, Any]:
        url = f"{BASE_URL}/api/widgets/{path}/{quote(usecase_id)}"
        try:
            async with self._session.get(
                url, headers={"User-Agent": USER_AGENT}, timeout=aiohttp.ClientTimeout(total=20)
            ) as resp:
                resp.raise_for_status()
                body = await resp.json()
        except (TimeoutError, aiohttp.ClientError, ValueError) as err:
            raise FollSmartError(f"{usecase_id}: {err}") from err
        if not isinstance(body, dict) or body.get("error") or not isinstance(body.get("data"), dict):
            raise FollSmartError(f"{usecase_id}: unexpected response {str(body)[:200]}")
        return body["data"]
