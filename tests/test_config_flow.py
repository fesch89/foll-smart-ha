"""Config flow tests."""

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.foll_smart.const import DOMAIN


@pytest.fixture(autouse=True)
def _no_setup(monkeypatch):
    monkeypatch.setattr("custom_components.foll_smart.async_setup_entry", _ok)


async def _ok(hass, entry):
    return True


async def test_user_flow(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"categories": []})
    assert result["errors"] == {"base": "no_categories"}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"categories": ["parking"]})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"categories": ["parking"]}

    again = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert again["type"] is FlowResultType.ABORT
    assert again["reason"] == "single_instance_allowed"


async def test_options_flow(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={"categories": ["parking"]})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"categories": ["waste"]})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options == {"categories": ["waste"]}
    assert entry.state is ConfigEntryState.LOADED
