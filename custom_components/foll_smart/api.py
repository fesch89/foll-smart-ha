"""Client for the (undocumented) Foll smart dashboard API."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

import aiohttp

from .const import BASE_URL

USER_AGENT = "HomeAssistant-FollSmart/0.2"
TRAFFIC_URL = f"{BASE_URL}/api/detail/verkehrsmanagement/teu/auslastung"


class FollSmartError(Exception):
    """Request failed or the API returned an error."""


class FollSmartClient:
    """Fetch data from the dashboard's JSON endpoints."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def _get(self, url: str, data_type: type) -> Any:
        try:
            async with self._session.get(
                url, headers={"User-Agent": USER_AGENT}, timeout=aiohttp.ClientTimeout(total=20)
            ) as resp:
                resp.raise_for_status()
                body = await resp.json()
        except (TimeoutError, aiohttp.ClientError, ValueError) as err:
            raise FollSmartError(f"{url}: {err}") from err
        if not isinstance(body, dict) or body.get("error") or not isinstance(body.get("data"), data_type):
            raise FollSmartError(f"{url}: unexpected response {str(body)[:200]}")
        return body["data"]

    async def async_get_widget(self, path: str, usecase_id: str) -> dict[str, Any]:
        return await self._get(f"{BASE_URL}/api/widgets/{path}/{quote(usecase_id)}", dict)

    async def async_get_traffic(self) -> list[dict[str, Any]]:
        """Level of service of all TEU counters: [{"device_id", "direction_id", "los"}, ...]."""
        return await self._get(TRAFFIC_URL, list)
