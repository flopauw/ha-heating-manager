"""Pure, side-effect-free prototype of room heating decisions."""
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

@dataclass(frozen=True)
class Slot:
    weekdays: frozenset[int]
    start: int
    end: int
    temperature: float

    def matches(self, now: datetime) -> bool:
        minute = now.hour * 60 + now.minute
        return now.weekday() in self.weekdays and self.start <= minute < self.end

@dataclass(frozen=True)
class WindowRule:
    sources: frozenset[str]
    targets: frozenset[str]
    # Any open source blocks the targets; excluded contacts are not sources.

@dataclass(frozen=True)
class Decision:
    mode: Literal['heat', 'off']
    temperature: float | None
    reason: str


def decide(*, room: str, now: datetime, slots: tuple[Slot, ...], fallback: float,
           rules: tuple[WindowRule, ...] = (), open_contacts: frozenset[str] = frozenset(),
           pause_temperature: float | None = 5, manual: float | None = None,
           vacation: float | None = None, override_until: datetime | None = None) -> Decision:
    """Evaluate current state, not the ordering of window events.

    This prototype does not implement device safety, sensor availability, or I/O.
    Caller must resolve presence-specific slots and validate configuration.
    """
    blocked = any(room in r.targets and bool(r.sources & open_contacts) for r in rules)
    if blocked and not (manual is not None and override_until is not None and now < override_until):
        return Decision('off' if pause_temperature is None else 'heat', pause_temperature, 'window')
    if blocked and manual is not None:
        return Decision('heat', manual, 'confirmed_override')
    if vacation is not None:
        return Decision('heat', vacation, 'vacation')
    if manual is not None:
        return Decision('heat', manual, 'manual')
    matches = [s for s in slots if s.matches(now)]
    if len(matches) > 1:
        raise ValueError('Overlapping schedule slots')
    return Decision('heat', matches[0].temperature if matches else fallback, 'schedule' if matches else 'fallback')
