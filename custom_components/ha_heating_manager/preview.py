"""Evaluate rooms without writing to any physical device."""
from datetime import datetime
from .engine import Slot, WindowRule, decide
from .model import validate_config

def preview(config, states, now: datetime):
    validate_config(config)
    rules = tuple(WindowRule(frozenset(r["sources"]), frozenset(r["targets"])) for r in config["rules"])
    # Unknown contacts conservatively block affected rooms and produce warnings.
    sources = set().union(*(r.sources for r in rules)) if rules else set()
    unknown = {c for c in sources if states.get(c) not in ("on", "off")}
    opened = frozenset(c for c in sources if states.get(c) == "on") | unknown
    result = {}
    for room in config["rooms"]:
        people = room.get("persons", [])
        away = bool(people) and all(states.get(p) == "not_home" for p in people)
        raw = room.get("away_slots", []) if away and room.get("away_slots") else room.get("slots", [])
        slots = tuple(Slot(frozenset(s["weekdays"]), s["start"], s["end"], s["temperature"]) for s in raw)
        decision = decide(room=room["id"], now=now, slots=slots, fallback=room["fallback"],
                          rules=rules, open_contacts=opened, pause_temperature=room.get("pause_temperature", 5))
        warnings = [f"contact_unavailable:{c}" for r in rules if room["id"] in r.targets for c in sorted(r.sources & unknown)]
        result[room["id"]] = {"mode": decision.mode, "temperature": decision.temperature,
                              "reason": decision.reason, "warnings": sorted(set(warnings)), "away": away}
    return result
