"""Bounded reference-temperature compensation, independent of HA."""
from .actuation import numeric

def compensated_target(target, actual, internal, low, high):
    if not all(numeric(v) for v in (target,actual,internal,low,high)) or low>high:
        return target
    # Compensate the difference between radiator and reference readings.
    correction=max(-3.0,min(3.0,internal-actual))
    return max(low,min(high,max(5,min(30,target+correction))))
