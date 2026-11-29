"""Data coordinator for Foll smart."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import FollSmartClient, FollSmartError
from .catalog import USE_CASES
from .const import CONF_CATEGORIES, DOMAIN, MAX_PARALLEL_REQUESTS, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)

type FollSmartConfigEntry = ConfigEntry[FollSmartCoordinator]


class FollSmartCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any] | None]]):
    """Poll all selected use cases; data maps use case id -> widget data (None if that one failed)."""

    def __init__(self, hass: HomeAssistant, entry: FollSmartConfigEntry, client: FollSmartClient) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, config_entry=entry, update_interval=SCAN_INTERVAL)
        self.client = client
        categories = entry.options.get(CONF_CATEGORIES, entry.data.get(CONF_CATEGORIES, []))
        self.use_cases = [uc for uc in USE_CASES if uc["category"] in categories]
        self._semaphore = asyncio.Semaphore(MAX_PARALLEL_REQUESTS)

    async def _fetch(self, use_case: dict[str, Any]) -> dict[str, Any] | None:
        async with self._semaphore:
            try:
                return await self.client.async_get_widget(use_case["path"], use_case["id"])
            except FollSmartError as err:
                _LOGGER.debug("Fetching %s failed: %s", use_case["id"], err)
                return None

    async def _fetch_traffic(self, traffic: list[dict[str, Any]]) -> list[dict[str, Any] | None]:
        """All TEU counters share one endpoint; map its rows back to the use cases."""
        if not traffic:
            return []
        async with self._semaphore:
            try:
                rows = await self.client.async_get_traffic()
            except FollSmartError as err:
                _LOGGER.debug("Fetching traffic failed: %s", err)
                return [None] * len(traffic)
        los = {(r.get("device_id"), r.get("direction_id")): r.get("los") for r in rows}
        return [
            {"los": los[key]} if (key := (uc["device_id"], uc["direction_id"])) in los else None
            for uc in traffic
        ]

    async def _async_update_data(self) -> dict[str, dict[str, Any] | None]:
        widgets = [uc for uc in self.use_cases if uc["category"] != "traffic"]
        traffic = [uc for uc in self.use_cases if uc["category"] == "traffic"]
        widget_results, traffic_results = await asyncio.gather(
            asyncio.gather(*(self._fetch(uc) for uc in widgets)), self._fetch_traffic(traffic)
        )
        results = [*widget_results, *traffic_results]
        if self.use_cases and all(r is None for r in results):
            raise UpdateFailed("No Foll smart location could be fetched")
        return {uc["id"]: r for uc, r in zip([*widgets, *traffic], results, strict=True)}
