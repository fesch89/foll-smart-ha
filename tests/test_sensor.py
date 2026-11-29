"""Sensor tests."""

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.foll_smart.const import DOMAIN

from .conftest import RESPONSES, setup, url_for

TAXI = "usecase_parkmanagement_am_bahnhof_taxi_und_sonderstellflaechen"
BAHNHOF = "usecase_temperatur_bahnhof"


def get(hass: HomeAssistant, uc_id: str, key: str):
    reg = er.async_get(hass)
    entity_id = reg.async_get_entity_id("sensor", DOMAIN, f"{uc_id}_{key}")
    assert entity_id, f"{uc_id}_{key} not registered"
    return hass.states.get(entity_id)


@pytest.mark.usefixtures("mock_api")
async def test_states(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    await setup(hass, entry)
    assert get(hass, BAHNHOF, "temperature").state == "1.7"
    assert get(hass, BAHNHOF, "humidity").state == "74"
    assert get(hass, "usecase_gruenflaechenmanagement_frankfurter_straße", "soil_moisture").state == "95"
    street = "usecase_parkmanagement_kurfürstenstraße"
    assert get(hass, street, "free").state == "14"
    assert get(hass, street, "occupancy").state == "73.1"
    assert get(hass, street, "free").attributes["latitude"] == pytest.approx(50.5574079)
    garage = get(hass, "usecase_parkmanagement_parkhaus_richthalle", "free")
    assert garage.state == "161"
    assert garage.attributes["facility_name"].startswith("DE - Fulda")
    assert get(hass, TAXI, "free").state == STATE_UNKNOWN
    assert get(hass, TAXI, "capacity").state == STATE_UNKNOWN


@pytest.mark.usefixtures("mock_api")
async def test_waste(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    await setup(hass, entry)
    uc = "usecase_abfall_parkplatz_ochsenwiese"
    state = get(hass, uc, "fill_level_eui-a840412e6d60302d")
    assert state.state == "13"
    assert state.attributes["friendly_name"].endswith("Fill level Braunglas")
    # three Papier containers at this location get a unique suffix
    assert (
        get(hass, uc, "fill_level_eui-24e124329f466322")
        .attributes["friendly_name"]
        .endswith("Fill level Papier 6322")
    )


async def test_one_location_fails(
    hass: HomeAssistant, entry: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    for uc_id, body in RESPONSES.items():  # first matching mock wins, so register the failure alone
        if uc_id == BAHNHOF:
            aioclient_mock.get(url_for(uc_id), status=500)
        else:
            aioclient_mock.get(url_for(uc_id), json=body)
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert get(hass, BAHNHOF, "temperature").state == STATE_UNAVAILABLE
    assert get(hass, BAHNHOF, "humidity").state == STATE_UNAVAILABLE
    assert get(hass, "usecase_temperatur_esperanto", "temperature").state != STATE_UNAVAILABLE


async def test_all_fail(
    hass: HomeAssistant, entry: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    for uc_id in RESPONSES:
        aioclient_mock.get(url_for(uc_id), status=500)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY


@pytest.mark.usefixtures("mock_api")
async def test_only_temperature(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={"categories": ["temperature"]})
    entry.add_to_hass(hass)
    await setup(hass, entry)
    assert len(er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)) == 18
