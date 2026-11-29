"""Fixtures for Foll smart tests."""

import json
from pathlib import Path
from urllib.parse import quote

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.foll_smart.catalog import USE_CASES
from custom_components.foll_smart.const import BASE_URL, CATEGORIES, DOMAIN

pytest_plugins = "pytest_homeassistant_custom_component"

RESPONSES = json.loads((Path(__file__).parent / "fixtures" / "responses.json").read_text())
PATHS = {uc["id"]: uc["path"] for uc in USE_CASES}


def url_for(uc_id: str) -> str:
    return f"{BASE_URL}/api/widgets/{PATHS[uc_id]}/{quote(uc_id)}"


@pytest.fixture(autouse=True)
def _auto_enable_custom_integrations(enable_custom_integrations):
    """Allow loading custom_components in every test."""


@pytest.fixture
def mock_api(aioclient_mock: AiohttpClientMocker) -> AiohttpClientMocker:
    for uc_id, body in RESPONSES.items():
        aioclient_mock.get(url_for(uc_id), json=body)
    return aioclient_mock


@pytest.fixture
def entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, data={"categories": CATEGORIES})
    entry.add_to_hass(hass)
    return entry


async def setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
