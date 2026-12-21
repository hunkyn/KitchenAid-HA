"""Constants for the KitchenAid Oven integration."""

from .vendor.whirlpool.backendselector import Brand, Region

DOMAIN = "kitchenaid_oven"
CONF_BRAND = "brand"

REGIONS_CONF_MAP = {
    "EU": Region.EU,
    "US": Region.US,
}

BRANDS_CONF_MAP = {
    "Whirlpool": Brand.Whirlpool,
    "Maytag": Brand.Maytag,
    "KitchenAid": Brand.KitchenAid,
    "Consul": Brand.Consul,
}

DEFAULT_REGION = "US"
DEFAULT_BRAND = "KitchenAid"
