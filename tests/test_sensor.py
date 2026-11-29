"""Sensor tests."""

import copy

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.foll_smart.catalog import USE_CASES
from custom_components.foll_smart.const import DOMAIN

from .conftest import RESPONSES, register_mocks, setup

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
    register_mocks(aioclient_mock, fail=(BAHNHOF,))
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert get(hass, BAHNHOF, "temperature").state == STATE_UNAVAILABLE
    assert get(hass, BAHNHOF, "humidity").state == STATE_UNAVAILABLE
    assert get(hass, "usecase_temperatur_esperanto", "temperature").state != STATE_UNAVAILABLE


async def test_all_fail(
    hass: HomeAssistant, entry: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    register_mocks(aioclient_mock, fail=(*RESPONSES, "_traffic"))
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY


@pytest.mark.usefixtures("mock_api")
async def test_only_temperature(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={"categories": ["temperature"]})
    entry.add_to_hass(hass)
    await setup(hass, entry)
    assert len(er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)) == 18


LIGHT = "usecase_leuchtenmanagement_leipziger_straße_oben"


@pytest.mark.usefixtures("mock_api")
async def test_lighting(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    await setup(hass, entry)
    data = RESPONSES[LIGHT]["data"]
    assert get(hass, LIGHT, "light_fixtures").state == str(data["total_light_fixtures"])
    assert get(hass, LIGHT, "lights_online").state == str(data["online"])
    assert get(hass, LIGHT, "lights_offline").state == str(data["offline"])
    energy = get(hass, LIGHT, "energy_savings")
    assert float(energy.state) == pytest.approx(data["energy_savings"], rel=1e-3)
    assert energy.attributes["unit_of_measurement"] == "kWh"
    assert float(get(hass, LIGHT, "co2_savings").state) == pytest.approx(data["co2_savings"], rel=1e-3)


def traffic_ids() -> list[str]:
    return [uc["id"] for uc in USE_CASES if uc["category"] == "traffic"]


async def test_traffic_states(
    hass: HomeAssistant, entry: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    ucs = [uc for uc in USE_CASES if uc["category"] == "traffic"]
    body = copy.deepcopy(RESPONSES["_traffic"])
    key = lambda uc: (uc["device_id"], uc["direction_id"])  # noqa: E731
    rows = {(r["device_id"], r["direction_id"]): r for r in body["data"]}
    rows[key(ucs[0])]["los"] = 3
    rows[key(ucs[1])]["los"] = 1
    rows[key(ucs[2])]["los"] = 7
    body["data"].remove(rows[key(ucs[3])])
    register_mocks(aioclient_mock, traffic=body)
    await setup(hass, entry)
    assert [get(hass, uc["id"], "traffic_status").state for uc in ucs[:4]] == [
        "jam",
        "slow",
        STATE_UNKNOWN,
        STATE_UNAVAILABLE,
    ]
    assert get(hass, ucs[4]["id"], "traffic_status").state == "free"


async def test_traffic_endpoint_fails(
    hass: HomeAssistant, entry: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    register_mocks(aioclient_mock, fail=("_traffic",))
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert all(get(hass, i, "traffic_status").state == STATE_UNAVAILABLE for i in traffic_ids())
    assert get(hass, BAHNHOF, "temperature").state == "1.7"
