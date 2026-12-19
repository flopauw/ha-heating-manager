"""Pure command planner. Never sends device commands."""
from math import isfinite
from decimal import Decimal, ROUND_HALF_UP

def numeric(value):
    return isinstance(value,(int,float)) and not isinstance(value,bool) and isfinite(value)

def plan_room(room, decision, devices, frost=7):
    """Return proposed service calls and warnings; refuse ambiguous capabilities.

    External readings can provide bounded setpoint compensation.
    Frost protection is a proposed room-level safeguard, not a hardware guarantee.
    """
    actual=decision.get("actual_temperature")
    mode=decision.get("mode")
    target=decision.get("temperature")
    warnings=[]
    commands=[]
    if not numeric(actual):
        return {"commands":[],"warnings":["room_temperature_unavailable"]}
    if mode not in ("heat","off"):
        return {"commands":[],"warnings":["invalid_mode"]}
    if actual <= frost:
        mode,target="heat",max(frost+2,target if numeric(target) else frost+2)
        warnings.append("frost_protection")
    if mode=="heat" and (not numeric(target) or not 5<=target<=30):
        return {"commands":[],"warnings":["invalid_target"]}
    for entity in room["thermostats"]:
        state=devices.get(entity,{})
        modes=state.get("hvac_modes",[])
        if state.get("state") in (None,"unknown","unavailable"):
            warnings.append("device_unavailable:"+entity)
            continue
        if mode not in modes:
            warnings.append("unsupported_mode:"+entity)
            continue
        if mode=="off":
            if state["state"]!="off":
                commands.append({"service":"set_hvac_mode","entity_id":entity,"data":{"hvac_mode":"off"}})
            continue
        if not state.get("supported_features",0)&1:
            warnings.append("unsupported_target:"+entity)
            continue
        low,high,step=(state.get(k) for k in ("min_temp","max_temp","target_temp_step"))
        if not all(numeric(v) for v in (low,high,step)) or step<=0 or low>high or state.get("unit")!="°C":
            warnings.append("unsupported_capabilities:"+entity)
            continue
        device_target=target
        if decision.get('temperature_source')=='external' and decision.get('reason')!='window' and actual>frost:
            from .regulation import compensated_target
            device_target=compensated_target(target,actual,state.get('current_temperature'),low,high)
        if not low<=device_target<=high:
            warnings.append("target_out_of_range:"+entity)
            continue
        dlow,dstep=Decimal(str(low)),Decimal(str(step))
        rounded=float(dlow+((Decimal(str(device_target))-dlow)/dstep).quantize(Decimal("1"),rounding=ROUND_HALF_UP)*dstep)
        if not low<=rounded<=high:
            warnings.append("target_out_of_range:"+entity)
            continue
        if state["state"]!="heat" or not numeric(state.get("temperature")) or abs(state["temperature"]-rounded)>0.001:
            commands.append({"service":"set_temperature","entity_id":entity,"data":{"temperature":rounded,"hvac_mode":"heat"}})
    return {"commands":commands,"warnings":warnings}
