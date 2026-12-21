# KitchenAid `ddm_cooking_spice_kasingle_v1` oven support — report

## Status summary

- Library patch: **done** in fork branch
  `hunkyn/whirlpool-sixth-sense:add-kitchenaid-spice-kasingle`.
- Tests: **164 passed** with Python 3.14 (`pytest -q`).
- Custom integration: **done**, pushed to `hunkyn/KitchenAid-HA` (branch `main`,
  tag/release `v0.1.0`). It bundles the patched library (2.2.0) and must be added
  to HACS as `https://github.com/hunkyn/KitchenAid-HA`.
- Fork `hunkyn/homeassistant-whirlpool-oven` was created from
  `MizterB/homeassistant-whirlpool-oven`, but the integration code could not be
  pushed there from this environment. Use `hunkyn/KitchenAid-HA` for HACS.
- Phase 1 raw data and Phase 5 live testing: **not done** (see below).

## Phase 1 / Phase 3 — raw data and attribute names

The cloud environment has no access to the KitchenAid account password, so the
CLI capture could not be run here. No raw attribute map was captured and the
model number and SAID are not recorded yet.

What is known: the library `whirlpool/httpapi/oven.py` reads these keys:

- `OvenUpperCavity_OpStatusState` (cavity state)
- `OvenUpperCavity_DisplaySetLightOn` (light)
- `OvenUpperCavity_OpStatusDoorOpen` (door)
- `OvenUpperCavity_DisplStatusDisplayTemp` (current temp, 1/10 °C)
- `OvenUpperCavity_CycleSetTargetTemp` (target temp, 1/10 °C)
- `OvenUpperCavity_CycleSetCommonMode` (cook mode)
- `OvenUpperCavity_OpSetOperations` (cancel/start/modify)
- `OvenUpperCavity_CycleSetPreheatOn`, `OvenUpperCavity_TimeStatusCycleTimeElapsed`
- `Sys_DisplaySetBrightnessPercent`, `Sys_OperationSetControlLock`, `Sys_OperationSetSabbathModeEnabled`
- `KitchenTimer01_StatusState`, `KitchenTimer01_SetTimeSet`, `KitchenTimer01_StatusTimeRemaining`

Which of those the appliance actually sends must still be confirmed. Two ways to
get the data without giving the password to anyone:

1. On the Mac, in the library fork:
   `python dump_unsupported.py -b kitchenaid -r US -e "<email>" -p "<password>"`
   (password is typed locally; `raw.json` is in `.gitignore`).
2. In Home Assistant, after the integration is installed: Settings → Devices &
   Services → KitchenAid Oven → three-dot menu → **Download diagnostics**. The
   diagnostics file includes the full `raw` attribute map with identifiers
   redacted.

If the raw keys use `OvenUpperCavity_*`, the list addition is enough. If the
prefix differs, an `Oven` subclass or prefix override is needed. If the payload
is a state envelope like AWS IoT `state/update`, stop and discuss before adding
a parser.

## Phase 2 — library changes

File `whirlpool/httpapi/appliancesmanager.py`, `oven_models` list:

```python
"ddm_cooking_spice_kasingle_v1",  # KitchenAid single cavity range/oven
```

Tests:

- Added a `DDM_COOKING_SPICE_KASINGLE_V1` fixture appliance (`SAIDOVEN4`) in
  `tests/data/shared_appliances.json` (the shared list keeps existing oven
  ordering stable; listing fixtures without `mock_data.json` entries now get a
  minimal default payload in `tests/conftest.py`).
- Added `test_spice_kasingle_range_is_added_as_oven` asserting
  `len(manager.ovens) == 1` and no unsupported appliances.
- Added `dump_unsupported.py` and ignored `raw.json` in `.gitignore`.
- AWS IoT manager was not changed.
- Result: `164 passed` on Python 3.14.

## Phase 4 — custom integration

Repository: `https://github.com/hunkyn/KitchenAid-HA` (HACS custom repository).

```
custom_components/kitchenaid_oven/
  __init__.py, binary_sensor.py, button.py, config_flow.py, const.py,
  diagnostics.py, entity.py, light.py, manifest.json, number.py, select.py,
  sensor.py, strings.json, translations/en.json,
  vendor/whirlpool/   # patched whirlpool-sixth-sense 2.2.0, relative imports unchanged
hacs.json, LICENSE, README.md
```

- Domain `kitchenaid_oven`, title **KitchenAid Oven**, version `0.1.0`,
  `config_flow: true`, `iot_class: cloud_polling`, `requirements: []`,
  `dependencies: []`.
- Config flow fields: email, password, region (default US), brand (default
  KitchenAid). Errors include `invalid_auth`, `no_appliances`, `cannot_connect`,
  `account_locked`, `unknown`.
- Oven entities: state, current temperature, target temperature (number), cook
  mode (select), door (binary sensor and sensor), light, stop button, kitchen
  timer remaining and state.
- Diagnostics exports raw attribute data with IDs and credentials redacted.
- `hacs.json`: name "KitchenAid Oven", `homeassistant` minimum `2025.11.0`.
- Checked: Python 3.14 compile of all integration files and JSON validation passed.
  Home Assistant itself was not run here, so runtime setup is unverified.

## Phase 5 — install and test

Not run in this environment. Nothing below has been tested against the real
appliance yet.

1. HACS → Integrations → three-dot menu → Custom repositories → add
   `https://github.com/hunkyn/KitchenAid-HA` (Integration) → download → restart.
2. Settings → Devices & Services → Add Integration → **KitchenAid Oven** →
   email, password, Region `US`, Brand `KitchenAid`.
3. Check the device entities: state, door, light, current temp, target temp,
   cook mode, timers, stop button.
4. Open the door; check the door entity changes.
5. Turn the light on and off from HA; check the real oven.
6. Set a bake temperature and stop it (only with user OK for a real cook).
7. Check logs for `Unsupported appliance data model`, `Unknown cavity state`,
   auth errors.
8. After it works, delete the core `whirlpool:87CP` entry to avoid two sessions
   polling the same account.

Log line before (from the task description):
`WARNING (MainThread) [whirlpool.appliancesmanager] Unsupported appliance data model ddm_cooking_spice_kasingle_v1`

Log after: not checked yet.

## Phase 6 — upstream PRs

Not opened. The library branch is ready for a PR to
`abmantis/whirlpool-sixth-sense` when you approve. No change beyond the library
model list was needed in the integration code, so no `home-assistant/core` issue
is opened yet; confirm with raw data first.
