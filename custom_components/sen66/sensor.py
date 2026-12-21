"""Sensor platform for Sensirion SEN66."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfDensity, EntityCategory, UnitOfRatio, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SEN66Coordinator

@dataclass(frozen=True, kw_only=True)
class SEN66SensorEntityDescription(SensorEntityDescription):
    """Describes a Sensirion SEN66 sensor."""

    value_fn: Callable[[dict[str, Any]], float | str | None]


SENSORS: tuple[SEN66SensorEntityDescription, ...] = (
    SEN66SensorEntityDescription(
        key="v_MassPM1",
        translation_key="mass_pm1",
        native_unit_of_measurement=UnitOfDensity.MICROGRAMS_PER_CUBIC_METER,
        device_class=SensorDeviceClass.PM1,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda d: d.get("v_MassPM1"),
    ),
    SEN66SensorEntityDescription(
        key="v_MassPM2",
        translation_key="mass_pm2",
        native_unit_of_measurement=UnitOfDensity.MICROGRAMS_PER_CUBIC_METER,
        device_class=SensorDeviceClass.PM25,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda d: d.get("v_MassPM2"),
    ),
    SEN66SensorEntityDescription(
        key="v_MassPM4",
        translation_key="mass_pm4",
        native_unit_of_measurement=UnitOfDensity.MICROGRAMS_PER_CUBIC_METER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        icon="mdi:molecule",
        value_fn=lambda d: d.get("v_MassPM4"),
    ),
    SEN66SensorEntityDescription(
        key="v_MassPM10",
        translation_key="mass_pm10",
        native_unit_of_measurement=UnitOfDensity.MICROGRAMS_PER_CUBIC_METER,
        device_class=SensorDeviceClass.PM10,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda d: d.get("v_MassPM10"),
    ),
    SEN66SensorEntityDescription(
        key="v_hum",
        translation_key="humidity",
        native_unit_of_measurement=UnitOfRatio.PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        icon="mdi:water-percent",
        value_fn=lambda d: d.get("v_hum"),
    ),
    SEN66SensorEntityDescription(
        key="v_temp",
        translation_key="temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        icon="mdi:thermometer",
        value_fn=lambda d: d.get("v_temp"),
    ),
    SEN66SensorEntityDescription(
        key="v_voc",
        translation_key="voc_index",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        icon="mdi:approximately-equal",
        value_fn=lambda d: d.get("v_voc"),
    ),
    SEN66SensorEntityDescription(
        key="v_nox",
        translation_key="nox_index",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        icon="mdi:approximately-equal",
        value_fn=lambda d: d.get("v_nox"),
    ),
    SEN66SensorEntityDescription(
        key="v_co2",
        translation_key="num_co2",
        native_unit_of_measurement=UnitOfRatio.PARTS_PER_MILLION,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:molecule-co",
        suggested_display_precision=0,
        value_fn=lambda d: d.get("v_co2"),
    ),
    SEN66SensorEntityDescription(
        key="v_NumPM0",
        translation_key="num_pm0",
        native_unit_of_measurement="1/cm³",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda d: d.get("v_NumPM0"),
    ),
    SEN66SensorEntityDescription(
        key="v_NumPM1",
        translation_key="num_pm1",
        native_unit_of_measurement="1/cm³",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        icon="mdi:balloon",
        value_fn=lambda d: d.get("v_NumPM1"),
    ),
    SEN66SensorEntityDescription(
        key="v_NumPM2",
        translation_key="num_pm2",
        native_unit_of_measurement="1/cm³",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        icon="mdi:balloon",
        value_fn=lambda d: d.get("v_NumPM2"),
    ),
    SEN66SensorEntityDescription(
        key="v_NumPM4",
        translation_key="num_pm4",
        native_unit_of_measurement="1/cm³",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        icon="mdi:balloon",
        value_fn=lambda d: d.get("v_NumPM4"),
    ),
    SEN66SensorEntityDescription(
        key="v_NumPM10",
        translation_key="num_pm10",
        native_unit_of_measurement="1/cm³",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        icon="mdi:balloon",
        value_fn=lambda d: d.get("v_NumPM10"),
    ),
    SEN66SensorEntityDescription(
        key="v_StatusRegister",
        translation_key="status_register",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_visible_default=False,
        icon="mdi:list-status",
        value_fn=lambda d: d.get("v_StatusRegister"),
    )
)

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
    ) -> None:
    """Set up sensors from a config entry."""
    coordinator: SEN66Coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        SEN66Sensor(coordinator, entry, description)
        for description in SENSORS
    )

class SEN66Sensor(CoordinatorEntity[SEN66Coordinator], SensorEntity):
    """A sensor for the Sensirion SEN66."""

    entity_description: SEN66SensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: SEN66Coordinator,
        entry: ConfigEntry,
        description: SEN66SensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        unique_base = entry.unique_id or entry.entry_id
        self._attr_unique_id = f"{unique_base}_{description.key}"
        self._attr_suggested_object_id = description.key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Sensirion",
            model="SEN66",
            serial_number=coordinator.serial_number,
            sw_version=coordinator.firmware_version,
        )

    @property
    def native_value(self) -> float | str | None:
        """Return the sensor value."""
        if not self.coordinator.data:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
