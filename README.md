# HA Heating Manager

Universal heating management for Home Assistant. **Development preview; not ready for installation or live heating control.**

## Current implementation
- Pure room decision engine and validated configuration model.
- HA config entry and local per-instance storage.
- Administrator-only authenticated WebSocket API.
- Read-only preview using current Home Assistant contact and presence states.
- No physical device commands, telemetry or personal settings in this repository.

## Preview API
Commands (authenticated administrator connection):
- `ha_heating_manager/config/get`: read configuration.
- `ha_heating_manager/config/save`: replace validated configuration (config object).
- `ha_heating_manager/devices`: list candidate entities.
- `ha_heating_manager/preview`: compute current decisions without actuation.

Configuration currently consists of rooms and rules. Room IDs are stable local strings; slots use weekday numbers 0–6 (Monday–Sunday) and minutes from midnight; split overnight intervals at midnight. Rule sources are explicit binary sensor IDs and targets are room IDs. Unknown configured contacts conservatively block affected rooms in preview. Presence uses not_home states only at this stage.

## Tests
Run `python -m unittest discover -s tests -v`. The current suite defines 22 tests. HA runtime/API compatibility is not yet verified.

## Next milestones
1. Add revision-aware edits, HA integration tests, device capabilities and unavailable sensor handling.
2. Build responsive graphical room, schedule and rule editors and preview page.
3. Add persisted manual holds, vacation, safety, and virtual room climate entities.
4. Implement and test device adapters, notifications and history; keep actuation disabled by default.
5. Package a tagged Marketplace release, migrate settings locally and verify in preview before enabling live control.

MIT license.
