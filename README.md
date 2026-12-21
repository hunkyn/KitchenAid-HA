# KitchenAid Oven for Home Assistant

Custom integration that adds KitchenAid cooking appliances with the data model
`ddm_cooking_spice_kasingle_v1` (US single cavity range/oven) to Home Assistant.

It bundles a patched copy of the `whirlpool-sixth-sense` library (version 2.2.0)
so no pip dependency override is needed. The oven platform code is based on the
Home Assistant core `whirlpool` integration.

## Entities

- Oven state (standby, preheating, cooking)
- Oven current temperature, target temperature (number)
- Cook mode (select)
- Door (binary sensor)
- Light (switch)
- Stop cook (button)
- Kitchen timer remaining time and state

## Install with HACS

1. HACS → Integrations → three-dot menu → Custom repositories.
2. Add `https://github.com/hunkyn/homeassistant-whirlpool-oven` as an Integration.
3. Download **KitchenAid Oven** and restart Home Assistant.

## Configure

1. Settings → Devices & Services → Add Integration → **KitchenAid Oven**.
2. Enter the email and password of the KitchenAid app account that owns the
   appliance.
3. Keep Region `US` and Brand `KitchenAid`.
4. When the entities appear, remove the core **Whirlpool Appliances** entry for
   the same account to avoid two sessions polling the same cloud account.

The integration may request re-authentication when the cloud token expires.

## Diagnostics

Use the integration's **Download diagnostics** menu to export the raw attribute
map of the appliance. Sensitive IDs, serial numbers and credentials are redacted.

## Remove

1. Settings → Devices & Services → KitchenAid Oven → three-dot menu → Delete.
2. HACS → Integrations → KitchenAid Oven → three-dot menu → Remove.
3. Restart Home Assistant.

## Known limits

- The appliance is handled through the HTTP/legacy API, the same path the core
  Whirlpool integration uses.
- Only oven attributes are mapped. Unknown attribute keys from the cloud are
  kept in diagnostics but are not exposed as entities.
- Tested against Home Assistant 2026.12.3; the manifest declares 2025.11.0 as
  the minimum.
