"""Button platform for Sensirion SEN66."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.button import (
    ButtonDeviceClass,
    ButtonEntity,
    ButtonEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SEN66Coordinator


@dataclass(frozen=True, kw_only=True)
class SEN66ButtonEntityDescription(ButtonEntityDescription):
    """Describes an SEN66 action button."""

    press_fn: Callable[[SEN66Coordinator], None]


BUTTONS: tuple[SEN66ButtonEntityDescription, ...] = (
    SEN66ButtonEntityDescription(
        key="start_fan_cleaning",
        translation_key="start_fan_cleaning",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:fan",
        press_fn=lambda c: c.start_fan_cleaning(),
    ),
    SEN66ButtonEntityDescription(
        key="clear_status_register",
        translation_key="clear_status_register",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:eraser",
        press_fn=lambda c: c.clear_status_register(),
    ),
    SEN66ButtonEntityDescription(
        key="activate_heater",
        translation_key="activate_heater",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:heat-wave",
        press_fn=lambda c: c.activate_heater(),
    ),
    SEN66ButtonEntityDescription(
        key="reset",
        translation_key="reset",
        icon="mdi:restore",
        device_class=ButtonDeviceClass.RESTART,
        entity_category=EntityCategory.CONFIG,
        press_fn=lambda c: c.reset_device(),
    ),
    SEN66ButtonEntityDescription(
        key="stop_sensor",
        translation_key="stop_sensor",
        icon="mdi:stop",
        entity_category=EntityCategory.CONFIG,
        press_fn=lambda c: c.stop_sensor(),         # not closing bus
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up SEN66 button entities from a config entry."""
    coordinator: SEN66Coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        SEN66Button(coordinator, entry, description)
        for description in BUTTONS
    )


class SEN66Button(CoordinatorEntity[SEN66Coordinator], ButtonEntity):
    """Action button for the Sensirion SEN66."""

    entity_description: SEN66ButtonEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: SEN66Coordinator,
        entry: ConfigEntry,
        description: SEN66ButtonEntityDescription,
    ) -> None:
        """Initialize the button."""
        super().__init__(coordinator)
        self.entity_description = description
        unique_base = entry.unique_id or entry.entry_id
        self._attr_unique_id = f"{unique_base}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Sensirion",
            model="SEN66",
            serial_number=coordinator.serial_number,
            sw_version=coordinator.firmware_version,
        )

    async def async_press(self) -> None:
        """Execute the button action and refresh coordinator data."""
        await self.hass.async_add_executor_job(
            self.entity_description.press_fn,
            self.coordinator,
        )
        await self.coordinator.async_request_refresh()
