"""Binary sensor platform for the KitchenAid Oven integration."""

from typing import override

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import KitchenAidOvenConfigEntry
from .entity import KitchenAidOvenCavityEntity
from .vendor.whirlpool.oven import Cavity as OvenCavity, Oven

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: KitchenAidOvenConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensor platform."""
    appliances_manager = config_entry.runtime_data
    async_add_entities(
        KitchenAidOvenDoorSensor(oven, cavity)
        for oven in appliances_manager.ovens
        for cavity in (OvenCavity.Upper, OvenCavity.Lower)
        if oven.get_oven_cavity_exists(cavity)
    )


class KitchenAidOvenDoorSensor(KitchenAidOvenCavityEntity, BinarySensorEntity):
    """Door sensor for an oven cavity."""

    _appliance: Oven
    _attr_device_class = BinarySensorDeviceClass.DOOR

    def __init__(self, appliance: Oven, cavity: OvenCavity) -> None:
        """Initialize the oven door sensor."""
        super().__init__(appliance, cavity, "oven_door", "-door")

    @property
    @override
    def is_on(self) -> bool | None:
        """Return true if the door is open."""
        return self._appliance.get_door_opened(self.cavity)
