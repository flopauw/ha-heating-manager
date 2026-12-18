# HA Heating Manager

Universal local heating management for Home Assistant. **Development preview 0.2.0 — no physical device control. Not yet runtime-verified or released.**

## Implemented
- Responsive German sidebar panel: overview, rooms, heating schedules, window rules, vacation, history.
- Local validated room configuration, multiple thermostats and contacts, reference sensor and presence selection.
- Read-only decisions: weekly schedules, absence schedules, window rules, manual holds, dated vacation, confirmed two-hour window override.
- External temperature reading with internal average fallback and warnings.
- Five-minute preview sampling and seven-day bounded in-memory history (cleared on restart).
- Long-open window warning after 30 minutes; no push delivery yet.
- Admin-only authenticated WebSocket API; no device commands.

All per-instance configuration stays local. No personal data in this repository.

## Development tests
Run `python -m unittest discover -s tests -v`. CI also checks Python and JavaScript syntax. These checks are not Home Assistant runtime integration tests.

## Remaining before live control
- Verify installation and lifecycle in Home Assistant; exercise UI and API.
- Add revision-aware edits, better schedule editing, persistent history and notification settings.
- Verify stale sensor detection, explicit trigger/release rule semantics, device capabilities, external sensor calibration, frost protection and fail-safe behavior.
- Add device adapters, virtual climate entities and integration tests. Keep actuation disabled by default.
- Migrate existing schedules locally, compare previews and test window rules before switching off legacy automations.

MIT license.
