"""Select platform for the KitchenAid Oven integration."""

from typing import Final, override

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import KitchenAidOvenConfigEntry
from .const import DOMAIN
from .entity import KitchenAidOvenCavityEntity
from .vendor.whirlpool.oven import Cavity as OvenCavity, CookMode, Oven

PARALLEL_UPDATES = 1

OVEN_COOK_MODES: Final[dict[CookMode, str]] = {
    CookMode.Standby: "standby",
    CookMode.Bake: "bake",
    CookMode.ConvectBake: "convection_bake",
    CookMode.Broil: "broil",
    CookMode.ConvectBroil: "convection_broil",
    CookMode.ConvectRoast: "convection_roast",
    CookMode.KeepWarm: "keep_warm",
    CookMode.AirFry: "air_fry",
}
OPTION_TO_OVEN_COOK_MODE: Final = {v: k for k, v in OVEN_COOK_MODES.items()}

# Target temperature (Celsius) used when a mode is selected while the oven is
# idle and has no target set yet.
DEFAULT_OVEN_TEMP = 175


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: KitchenAidOvenConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the select platform."""
    appliances_manager = config_entry.runtime_data
    async_add_entities(
        KitchenAidOvenCookModeSelect(oven, cavity)
        for oven in appliances_manager.ovens
        for cavity in (OvenCavity.Upper, OvenCavity.Lower)
        if oven.get_oven_cavity_exists(cavity)
    )


class KitchenAidOvenCookModeSelect(KitchenAidOvenCavityEntity, SelectEntity):
    """Settable cook mode for an oven cavity."""

    _attr_options = list(OVEN_COOK_MODES.values())

    def __init__(self, appliance: Oven, cavity: OvenCavity) -> None:
        """Initialize the oven cook mode select."""
        super().__init__(appliance, cavity, "oven_cook_mode", "-cook_mode")

    @override
    @property
    def current_option(self) -> str | None:
        """Return the current cook mode, if it is a selectable one."""
        if (mode := self._appliance.get_cook_mode(self.cavity)) is None:
            return None
        return OVEN_COOK_MODES.get(mode)

    @override
    async def async_select_option(self, option: str) -> None:
        """Set the cook mode, keeping the current/last target temperature."""
        mode = OPTION_TO_OVEN_COOK_MODE[option]
        try:
            if mode is CookMode.Standby:
                # Standby is the idle state: the oven reaches it by cancelling
                # the current cook, not by starting a "standby" cook.
                result = await self._appliance.stop_cook(self.cavity)
            else:
                current = self._appliance.get_cook_mode(self.cavity)
                if current not in (None, CookMode.Standby, mode):
                    # Like the KitchenAid app, the oven doesn't change the mode
                    # of a running cook: it ignores the command.
                    raise ServiceValidationError(
                        translation_domain=DOMAIN,
                        translation_key="cook_mode_change_while_cooking",
                    )
                target = self._appliance.get_target_temp(self.cavity)
                if target is None:
                    target = DEFAULT_OVEN_TEMP
                result = await self._appliance.set_cook(
                    target_temp=target,
                    mode=mode,
                    cavity=self.cavity,
                )
            KitchenAidOvenCookModeSelect._check_service_request(result)
        except ValueError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="invalid_value_set",
            ) from err
