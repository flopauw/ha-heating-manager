"""Persistable operating modes and temperature readings; no device writes."""
from datetime import datetime, date, timedelta, timezone
from math import isfinite
from .model import temperature

def reading(value):
    try:
        v = float(value)
        return v if isfinite(v) and -40 <= v <= 80 else None
    except (ValueError, TypeError):
        return None

def celsius(value, unit):
    v = reading(value) if unit != "°F" else None
    if unit == "°F":
        try:
            v = reading((float(value)-32)*5/9)
        except (ValueError, TypeError):
            return None
    return v if unit in ("°C", "°F") else None

def room_temperature(room, states):
    warnings = []
    sensor = room.get("sensor")
    if sensor:
        s = states.get(sensor, {})
        value = celsius(s.get("state"), s.get("unit"))
        if value is not None:
            return value, "external", warnings
        warnings.append("external_sensor_unavailable")
    values = []
    for entity in room["thermostats"]:
        s = states.get(entity, {})
        value = celsius(s.get("current_temperature"), s.get("unit"))
        if s.get("state") in (None, "unknown", "unavailable") or value is None:
            warnings.append("thermostat_unavailable:" + entity)
        else:
            values.append(value)
    return (round(sum(values)/len(values), 1), "internal", warnings) if values else (None, "unavailable", warnings)

def instant(value):
    result = datetime.fromisoformat(value)
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("Timezone required")
    return result

def validate_operation(config):
    vacation = config.get("vacation")
    if vacation is not None:
        start, end = date.fromisoformat(vacation["start"]), date.fromisoformat(vacation["end"])
        if end < start:
            raise ValueError("Vacation end precedes start")
        temperature(vacation["temperature"])
    for room in config["rooms"]:
        hold = room.get("hold")
        if hold is None:
            continue
        temperature(hold["temperature"])
        if hold["kind"] not in ("next_phase", "duration", "permanent"):
            raise ValueError("Invalid manual hold")
        created = instant(hold["created"])
        if hold["kind"] != "permanent":
            expires = instant(hold["expires"])
            if expires <= created:
                raise ValueError("Invalid hold expiry")
        if hold.get("override_until"):
            end = instant(hold["override_until"])
            if not created < end <= created + timedelta(hours=2):
                raise ValueError("Window override limited to two hours")

def next_boundary(now, room):
    # Check actual UTC minute instants so daylight-saving transitions are respected.
    slots = room.get("slots", []) + room.get("away_slots", [])
    boundaries = {(day, m) for s in slots for day in s["weekdays"] for m in (s["start"], s["end"]) if m < 1440}
    boundaries |= {((day+1)%7, 0) for s in slots for day in s["weekdays"] if s["end"] == 1440}
    t = now.astimezone(timezone.utc).replace(second=0, microsecond=0)
    for i in range(1, 8*1440+1):
        candidate = (t + timedelta(minutes=i)).astimezone(now.tzinfo)
        if (candidate.weekday(), candidate.hour*60+candidate.minute) in boundaries:
            return candidate
    return None

def new_hold(room, now, kind, value, minutes=60, override=False):
    temperature(value)
    if kind not in ("next_phase", "duration", "permanent"):
        raise ValueError("Invalid hold duration")
    now_utc = now.astimezone(timezone.utc)
    hold = {"kind":kind, "temperature":value, "created":now_utc.isoformat()}
    if kind == "next_phase":
        end = next_boundary(now, room)
        if end is None:
            raise ValueError("No upcoming schedule phase; select a duration instead")
        hold["expires"] = end.astimezone(timezone.utc).isoformat()
    elif kind == "duration":
        if type(minutes) is not int or not 1 <= minutes <= 10080:
            raise ValueError("Duration must be between 1 minute and 7 days")
        hold["expires"] = (now_utc+timedelta(minutes=minutes)).isoformat()
    if override is True:
        hold["override_until"] = (now_utc+timedelta(hours=2)).isoformat()
    return hold

def active_modes(config, room, now):
    vacation = config.get("vacation")
    v = None
    if vacation and date.fromisoformat(vacation["start"]) <= now.date() <= date.fromisoformat(vacation["end"]):
        v = vacation["temperature"]
    hold = room.get("hold")
    if not hold or (hold["kind"] != "permanent" and now.astimezone(timezone.utc) >= instant(hold["expires"]).astimezone(timezone.utc)):
        return None, v, None
    return hold["temperature"], v, instant(hold["override_until"]) if hold.get("override_until") else None
