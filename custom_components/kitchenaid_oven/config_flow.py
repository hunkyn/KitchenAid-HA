"""Config flow for the KitchenAid Oven integration."""

from collections.abc import Mapping
import logging
from typing import Any, override

from aiohttp import ClientError
import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_PASSWORD, CONF_REGION, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    BRANDS_CONF_MAP,
    CONF_BRAND,
    DEFAULT_BRAND,
    DEFAULT_REGION,
    DOMAIN,
    REGIONS_CONF_MAP,
)
from .vendor.whirlpool.appliancesmanager import AppliancesManager
from .vendor.whirlpool.auth import AccountLockedError as WhirlpoolAccountLocked, Auth
from .vendor.whirlpool.backendselector import BackendSelector

_LOGGER = logging.getLogger(__name__)


STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_USERNAME): str,
        vol.Required(CONF_PASSWORD): str,
        vol.Required(CONF_REGION, default=DEFAULT_REGION): vol.In(
            list(REGIONS_CONF_MAP)
        ),
        vol.Required(CONF_BRAND, default=DEFAULT_BRAND): vol.In(
            list(BRANDS_CONF_MAP)
        ),
    }
)

REAUTH_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_PASSWORD): str,
        vol.Required(CONF_BRAND, default=DEFAULT_BRAND): vol.In(
            list(BRANDS_CONF_MAP)
        ),
    }
)


async def authenticate(
    hass: HomeAssistant, data: dict[str, str], check_appliances_exist: bool
) -> str | None:
    """Authenticate with the api and return an error key or None."""
    session = async_get_clientsession(hass)
    region = REGIONS_CONF_MAP[data[CONF_REGION]]
    brand = BRANDS_CONF_MAP[data[CONF_BRAND]]
    backend_selector = BackendSelector(brand, region)
    auth = Auth(backend_selector, data[CONF_USERNAME], data[CONF_PASSWORD], session)

    try:
        await auth.do_auth(store=False)
    except WhirlpoolAccountLocked:
        return "account_locked"
    except (TimeoutError, ClientError):
        return "cannot_connect"
    except Exception:
        _LOGGER.exception("Unexpected exception")
        return "unknown"

    if not auth.is_access_token_valid():
        return "invalid_auth"

    if check_appliances_exist:
        appliances_manager = AppliancesManager(backend_selector, auth, session)
        if not await appliances_manager.connect():
            return "cannot_connect"
        await appliances_manager.disconnect()

        if not appliances_manager.ovens and not appliances_manager.unsupported_appliances:
            return "no_appliances"

    return None


class KitchenAidOvenConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for KitchenAid Oven."""

    VERSION = 1

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Handle re-authentication."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm re-authentication."""
        errors: dict[str, str] = {}

        if user_input:
            reauth_entry = self._get_reauth_entry()
            data = {
                **reauth_entry.data,
                CONF_PASSWORD: user_input[CONF_PASSWORD],
                CONF_BRAND: user_input[CONF_BRAND],
            }
            error_key = await authenticate(self.hass, data, False)
            if not error_key:
                return self.async_update_reload_and_abort(reauth_entry, data=data)
            errors["base"] = error_key

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=REAUTH_SCHEMA,
            errors=errors,
            description_placeholders={"name": "KitchenAid Oven"},
        )

    @override
    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        """Handle the initial step."""
        if user_input is None:
            return self.async_show_form(
                step_id="user", data_schema=STEP_USER_DATA_SCHEMA
            )

        error_key = await authenticate(self.hass, user_input, True)
        if not error_key:
            await self.async_set_unique_id(
                user_input[CONF_USERNAME].lower(), raise_on_progress=False
            )
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=user_input[CONF_USERNAME], data=user_input
            )

        errors = {"base": error_key}
        return self.async_show_form(
            step_id="user", data_schema=STEP_USER_DATA_SCHEMA, errors=errors
        )
