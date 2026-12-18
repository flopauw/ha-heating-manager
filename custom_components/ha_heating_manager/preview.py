"""Evaluate rooms without writing to any physical device."""
from datetime import datetime
from .engine import Slot, WindowRule, decide
from .model import validate_config
from .operating import room_temperature, active_modes

def preview(config, states, now: datetime, readings=None):
    validate_config(config)
    rules = tuple(WindowRule(frozenset(r["sources"]), frozenset(r["targets"])) for r in config["rules"])
    # Unknown contacts conservatively block affected rooms and produce warnings.
    sources = set().union(*(r.sources for r in rules)) if rules else set()
    unknown = {c for c in sources if states.get(c) not in ("on", "off")}
    opened = frozenset(c for c in sources if states.get(c) == "on") | unknown
    result = {}
    for room in config["rooms"]:
        people = room.get("persons", [])
        away = bool(people) and all(states.get(p) not in (None, "home", "unknown", "unavailable") for p in people)
        raw = room.get("away_slots", []) if away and room.get("away_slots") else room.get("slots", [])
        slots = tuple(Slot(frozenset(s["weekdays"]), s["start"], s["end"], s["temperature"]) for s in raw)
        manual, vacation, override = active_modes(config, room, now)
        decision = decide(room=room["id"], now=now, slots=slots, fallback=room["fallback"],
                          rules=rules, open_contacts=opened, pause_temperature=room.get("pause_temperature", 5), manual=manual, vacation=vacation, override_until=override)
        warnings = [f"contact_unavailable:{c}" for r in rules if room["id"] in r.targets for c in sorted(r.sources & unknown)]
        actual, source, temperature_warnings = room_temperature(room, readings or {})
        warnings.extend(temperature_warnings)
        result[room["id"]] = {"mode": decision.mode, "temperature": decision.temperature,
                              "reason": decision.reason, "warnings": sorted(set(warnings)), "away": away, "actual_temperature": actual, "temperature_source": source}
    return result
