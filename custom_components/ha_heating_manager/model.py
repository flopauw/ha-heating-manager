"""Strict local configuration validation, independent of HA."""
import math
import re

def temperature(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 5 <= value <= 30:
        raise ValueError("Temperature must be between 5 and 30 °C")
    return value

def entities(values, domain):
    if not isinstance(values, list) or len(values) != len(set(values)) or any(not isinstance(x, str) or not re.fullmatch(domain + r"\.[a-z0-9_]+", x) for x in values):
        raise ValueError(f"Invalid or duplicate {domain} entities")

def validate_slots(slots):
    occupied = set()
    for slot in slots:
        temperature(slot["temperature"])
        start, end = slot["start"], slot["end"]
        days = slot["weekdays"]
        if type(start) is not int or type(end) is not int or not 0 <= start < end <= 1440:
            raise ValueError("Invalid time range; split overnight slots at midnight")
        if not days or any(type(d) is not int or not 0 <= d <= 6 for d in days) or len(days) != len(set(days)):
            raise ValueError("Invalid weekdays")
        for day in days:
            keys = {(day, minute) for minute in range(start, end)}
            if keys & occupied:
                raise ValueError("Overlapping schedule slots")
            occupied.update(keys)

def validate_config(config):
    if not isinstance(config, dict) or not {"rooms", "rules"} <= set(config) or set(config) - {"rooms", "rules", "vacation"}:
        raise ValueError("Invalid configuration")
    if not isinstance(config["rooms"], list) or not isinstance(config["rules"], list):
        raise ValueError("Rooms and rules must be lists")
    ids, thermostats, contacts = set(), set(), set()
    for room in config["rooms"]:
        rid = room["id"]
        if not isinstance(rid, str) or not re.fullmatch(r"[a-z0-9_]+", rid) or rid in ids:
            raise ValueError("Invalid or duplicate room ID")
        ids.add(rid)
        if not isinstance(room["name"], str) or not room["name"].strip():
            raise ValueError("Room name required")
        entities(room["thermostats"], "climate")
        if not room["thermostats"] or thermostats.intersection(room["thermostats"]):
            raise ValueError("Each thermostat must belong to exactly one room")
        thermostats.update(room["thermostats"])
        entities(room.get("contacts", []), "binary_sensor")
        contacts.update(room.get("contacts", []))
        if room.get("sensor") is not None:
            entities([room["sensor"]], "sensor")
        temperature(room["fallback"])
        if room.get("pause_temperature") is not None:
            temperature(room["pause_temperature"])
        validate_slots(room.get("slots", []))
        entities(room.get("persons", []), "person")
        validate_slots(room.get("away_slots", []))
    rule_ids = set()
    for rule in config["rules"]:
        rid = rule["id"]
        if not isinstance(rid, str) or not rid or rid in rule_ids:
            raise ValueError("Invalid or duplicate rule ID")
        rule_ids.add(rid)
        entities(rule["sources"], "binary_sensor")
        if not rule["sources"] or not set(rule["sources"]) <= contacts:
            raise ValueError("Rule must reference configured contacts")
        if not rule["targets"] or not set(rule["targets"]) <= ids:
            raise ValueError("Rule must reference configured rooms")
    from .operating import validate_operation
    validate_operation(config)
    return config
