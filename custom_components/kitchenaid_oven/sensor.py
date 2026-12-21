"""Sensor platform for the KitchenAid Oven integration."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import override

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType

from . import KitchenAidOvenConfigEntry
from .entity import KitchenAidOvenCavityEntity, KitchenAidOvenEntity
from .vendor.whirlpool.oven import (
    Cavity as OvenCavity,
    CavityState as OvenCavityState,
    CookMode,
    KitchenTimerState,
    Oven,
)

PARALLEL_UPDATES = 1

OVEN_CAVITY_STATE = {
    OvenCavityState.Standby: "standby",
    OvenCavityState.Preheating: "preheating",
    OvenCavityState.Cooking: "cooking",
}

OVEN_COOK_MODE = {
    CookMode.Standby: "standby",
    CookMode.Bake: "bake",
    CookMode.ConvectBake: "convection_bake",
    CookMode.Broil: "broil",
    CookMode.ConvectBroil: "convection_broil",
    CookMode.ConvectRoast: "convection_roast",
    CookMode.KeepWarm: "keep_warm",
    CookMode.AirFry: "air_fry",
}

KITCHEN_TIMER_STATE = {
    KitchenTimerState.Standby: "standby",
    KitchenTimerState.Running: "running",
    KitchenTimerState.Completed: "completed",
}


@dataclass(frozen=True, kw_only=True)
class KitchenAidOvenCavitySensorDescription(SensorEntityDescription):
    """Describes a KitchenAid oven cavity sensor entity."""

    value_fn: Callable[[Oven, OvenCavity], StateType]


OVEN_CAVITY_SENSORS: tuple[KitchenAidOvenCavitySensorDescription, ...] = (
    KitchenAidOvenCavitySensorDescription(
        key="oven_state",
        translation_key="oven_state",
        device_class=SensorDeviceClass.ENUM,
        options=list(OVEN_CAVITY_STATE.values()),
        value_fn=lambda oven, cavity: (
            OVEN_CAVITY_STATE.get(state)
            if (state := oven.get_cavity_state(cavity)) is not None
            else None
        ),
    ),
    KitchenAidOvenCavitySensorDescription(
        key="oven_cook_mode",
        translation_key="oven_cook_mode",
        device_class=SensorDeviceClass.ENUM,
        options=list(OVEN_COOK_MODE.values()),
        value_fn=lambda oven, cavity: (
            OVEN_COOK_MODE.get(cook_mode)
            if (cook_mode := oven.get_cook_mode(cavity)) is not None
            else None
        ),
    ),
    KitchenAidOvenCavitySensorDescription(
        key="oven_current_temperature",
        translation_key="oven_current_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        value_fn=lambda oven, cavity: oven.get_temp(cavity),
    ),
    KitchenAidOvenCavitySensorDescription(
        key="oven_target_temperature",
        translation_key="oven_target_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        value_fn=lambda oven, cavity: oven.get_target_temp(cavity),
    ),
    KitchenAidOvenCavitySensorDescription(
        key="oven_door",
        translation_key="oven_door",
        value_fn=lambda oven, cavity: oven.get_door_opened(cavity),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: KitchenAidOvenConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensor platform."""
    appliances_manager = config_entry.runtime_data

    oven_cavity_sensors = [
        KitchenAidOvenCavitySensor(oven, cavity, description)
        for oven in appliances_manager.ovens
        for cavity in (OvenCavity.Upper, OvenCavity.Lower)
        if oven.get_oven_cavity_exists(cavity)
        for description in OVEN_CAVITY_SENSORS
    ]
    oven_timer_sensors = [
        sensor
        for oven in appliances_manager.ovens
        for sensor in (
            KitchenAidOvenTimerRemainingSensor(oven),
            KitchenAidOvenTimerStateSensor(oven),
        )
    ]

    async_add_entities([*oven_cavity_sensors, *oven_timer_sensors])


class KitchenAidOvenCavitySensor(KitchenAidOvenCavityEntity, SensorEntity):
    """A KitchenAid oven cavity sensor."""

    def __init__(
        self,
        oven: Oven,
        cavity: OvenCavity,
        description: KitchenAidOvenCavitySensorDescription,
    ) -> None:
        """Initialize the oven cavity sensor."""
        super().__init__(
            oven, cavity, description.translation_key, f"-{description.key}"
        )
        self.entity_description = description

    @property
    @override
    def native_value(self) -> StateType:
        """Return native value of sensor."""
        return self.entity_description.value_fn(self._appliance, self.cavity)


class KitchenAidOvenTimerRemainingSensor(KitchenAidOvenEntity, SensorEntity):
    """Remaining time of the oven kitchen timer."""

    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = "s"
    _attr_translation_key = "oven_timer_remaining"

    def __init__(self, appliance: Oven) -> None:
        """Initialize the timer sensor."""
        super().__init__(appliance, unique_id_suffix="-timer_remaining")

    @property
    @override
    def native_value(self) -> int | None:
        """Return seconds remaining on the kitchen timer."""
        return self._appliance.get_kitchen_timer(1).get_remaining_time()


class KitchenAidOvenTimerStateSensor(KitchenAidOvenEntity, SensorEntity):
    """State of the oven kitchen timer."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = list(KITCHEN_TIMER_STATE.values())
    _attr_translation_key = "oven_timer_state"

    def __init__(self, appliance: Oven) -> None:
        """Initialize the timer sensor."""
        super().__init__(appliance, unique_id_suffix="-timer_state")

    @property
    @override
    def native_value(self) -> str | None:
        """Return the kitchen timer state."""
        state = self._appliance.get_kitchen_timer(1).get_state()
        return KITCHEN_TIMER_STATE.get(state) if state is not None else None
