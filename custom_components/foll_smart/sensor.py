"""Sensors for Foll smart."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    UnitOfEnergy,
    UnitOfMass,
    UnitOfPrecipitationDepth,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .catalog import CONTAINER_TYPES
from .const import DOMAIN, TRAFFIC_STATES
from .coordinator import FollSmartConfigEntry, FollSmartCoordinator

PARALLEL_UPDATES = 0

MODELS = {
    "abfall": "Abfallwirtschaft",
    "temperature": "Temperatur",
    "gruenflaechenmanagement": "Grünflächenmanagement",
    "parkmanagement": "Parkmanagement",
    "parkhausmanagement": "Parkhaus",
    "leuchtenmanagement": "Leuchtenmanagement",
    "traffic": "Verkehrsmanagement",
}


@dataclass(frozen=True, kw_only=True)
class FollSmartSensorDescription(SensorEntityDescription):
    """Sensor description with accessors into the widget data."""

    value_fn: Callable[[dict[str, Any]], StateType]
    attrs_fn: Callable[[dict[str, Any]], dict[str, Any]] | None = None
    placeholders: dict[str, str] = field(default_factory=dict)


def _count(key: str, translation_key: str | None = None, **kwargs: Any) -> FollSmartSensorDescription:
    return FollSmartSensorDescription(
        key=key, translation_key=translation_key or key, state_class=SensorStateClass.MEASUREMENT, **kwargs
    )


def _pct(key: str, translation_key: str | None = None, **kwargs: Any) -> FollSmartSensorDescription:
    return _count(key, translation_key, native_unit_of_measurement=PERCENTAGE, **kwargs)


def _street_free(d: dict[str, Any]) -> StateType:
    total = d.get("totalSpaces")
    return total - d.get("curOccupied", 0) if total else None


def _street_occupancy(d: dict[str, Any]) -> StateType:
    pct = d.get("occupationPercentage")
    return None if pct is None else round(pct, 1)


DESCRIPTIONS: dict[str, tuple[FollSmartSensorDescription, ...]] = {
    "temperature": (
        _count(
            "temperature",
            device_class=SensorDeviceClass.TEMPERATURE,
            native_unit_of_measurement=UnitOfTemperature.CELSIUS,
            value_fn=lambda d: d.get("temperature"),
        ),
        _pct("humidity", device_class=SensorDeviceClass.HUMIDITY, value_fn=lambda d: d.get("humidity")),
    ),
    "gruenflaechenmanagement": (
        _pct(
            "soil_moisture", device_class=SensorDeviceClass.MOISTURE, value_fn=lambda d: d.get("soilMoisture")
        ),
        _count(
            "rain_today",
            device_class=SensorDeviceClass.PRECIPITATION,
            native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
            value_fn=lambda d: d.get("rainAmountToday"),
        ),
        _pct("rain_probability", value_fn=lambda d: d.get("rainProbabilityToday")),
    ),
    "parkmanagement": (
        _count("free", value_fn=_street_free),
        _count("occupied", value_fn=lambda d: d.get("curOccupied")),
        _count("capacity", value_fn=lambda d: d.get("totalSpaces") or None),
        _pct(
            "occupancy",
            value_fn=_street_occupancy,
            attrs_fn=lambda d: {"trend": d.get("trendWillIncrease")},
        ),
    ),
    "parkhausmanagement": (
        _count(
            "free",
            value_fn=lambda d: d.get("shortTermFree"),
            attrs_fn=lambda d: {
                "facility_name": d.get("facility_name"),
                "last_reported": d.get("timestamp"),
                "opening_hours": d.get("opening_hours"),
            },
        ),
        _count("occupied", value_fn=lambda d: d.get("short_term_occupied")),
        _count("capacity", value_fn=lambda d: d.get("short_term_capacity")),
        _pct("occupancy", value_fn=lambda d: d.get("short_term_occupied_percentage")),
    ),
    "leuchtenmanagement": (
        _count("light_fixtures", value_fn=lambda d: d.get("total_light_fixtures")),
        _count("lights_online", value_fn=lambda d: d.get("online")),
        _count("lights_offline", value_fn=lambda d: d.get("offline")),
        FollSmartSensorDescription(
            key="energy_savings",
            translation_key="energy_savings",
            device_class=SensorDeviceClass.ENERGY,
            state_class=SensorStateClass.TOTAL_INCREASING,
            native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
            suggested_display_precision=0,
            value_fn=lambda d: d.get("energy_savings"),
        ),
        FollSmartSensorDescription(
            key="co2_savings",
            translation_key="co2_savings",
            device_class=SensorDeviceClass.WEIGHT,
            state_class=SensorStateClass.TOTAL_INCREASING,
            native_unit_of_measurement=UnitOfMass.KILOGRAMS,
            suggested_display_precision=0,
            value_fn=lambda d: d.get("co2_savings"),
        ),
    ),
    "traffic": (
        FollSmartSensorDescription(
            key="traffic_status",
            translation_key="traffic_status",
            device_class=SensorDeviceClass.ENUM,
            options=list(dict.fromkeys(TRAFFIC_STATES.values())),
            value_fn=lambda d: TRAFFIC_STATES.get(d.get("los"), "unknown"),
        ),
    ),
}


def _waste_descriptions(data: dict[str, Any]) -> list[FollSmartSensorDescription]:
    euis = sorted(data.get("sensor_data") or {})
    types = Counter(CONTAINER_TYPES.get(e, "Container") for e in euis)
    result = []
    for eui in euis:
        container = CONTAINER_TYPES.get(eui, "Container")
        if types[container] > 1:
            container = f"{container} {eui[-4:]}"
        result.append(
            _pct(
                f"fill_level_{eui}",
                "fill_level",
                value_fn=lambda d, eui=eui: (d.get("sensor_data") or {}).get(eui),
                placeholders={"container": container},
            )
        )
    return result


async def async_setup_entry(
    hass: HomeAssistant, entry: FollSmartConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    entities = []
    for uc in coordinator.use_cases:
        data = coordinator.data.get(uc["id"])
        if uc["path"] == "abfall":
            descriptions = _waste_descriptions(data) if data else []
        else:
            descriptions = DESCRIPTIONS[uc["path"]]
        entities.extend(FollSmartSensor(coordinator, uc, d) for d in descriptions)
    async_add_entities(entities)


class FollSmartSensor(CoordinatorEntity[FollSmartCoordinator], SensorEntity):
    """One value of one Foll smart location."""

    _attr_has_entity_name = True
    entity_description: FollSmartSensorDescription

    def __init__(
        self,
        coordinator: FollSmartCoordinator,
        use_case: dict[str, Any],
        description: FollSmartSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._uc = use_case
        self._attr_unique_id = f"{use_case['id']}_{description.key}"
        self._attr_translation_placeholders = description.placeholders
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, use_case["id"])},
            name=use_case["name"],
            manufacturer="Stadt Fulda",
            model=MODELS[use_case["path"]],
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://verwaltung.foll-smart.de/dashboard",
        )

    @property
    def _data(self) -> dict[str, Any] | None:
        return self.coordinator.data.get(self._uc["id"])

    @property
    def available(self) -> bool:
        return super().available and self._data is not None

    @property
    def native_value(self) -> StateType:
        return self.entity_description.value_fn(self._data) if self._data else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = {k: self._uc[k] for k in ("latitude", "longitude") if self._uc.get(k) is not None}
        if self._data and (fn := self.entity_description.attrs_fn):
            attrs.update({k: v for k, v in fn(self._data).items() if v is not None})
        return attrs
