# HA Heating Manager

Universal heating management for Home Assistant. Development prototype: not yet installable, no device control.

## Design
- Local per-instance storage, no personal data in the repository.
- Room configuration: multiple thermostats, contacts, optional reference temperature sensors.
- Weekly schedules, presence profiles, vacation and manual holds.
- Window rules with independent target rooms and explicit monitored contacts. All active blocks must clear before resuming the current schedule.
- Confirmed, time-limited override; hardware safety remains mandatory.
- Smartphone-first German interface; future localization.

## First milestone
Pure decision engine and unit tests. Run `python -m unittest discover -s tests -v`.

## Next milestones
1. Validate configuration, time zones, overnight schedules, presence, sensor availability, hysteresis, frost protection and expiry persistence.
2. Implement HA config flow, storage, coordinator, virtual room climate entities and authenticated UI API.
3. Implement mobile editor and preview/dry-run mode. Add real device adapter only after tests.
4. Add HA integration tests, manifest and Marketplace metadata; package a tagged release.
5. Migrate settings locally, compare decisions in dry-run and activate only after approval.

# ha-heating-manager
Flexible Heating Management for Homeassistant 
