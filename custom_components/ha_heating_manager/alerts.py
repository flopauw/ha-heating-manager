"""Preview alerts: no notification delivery or physical actuation."""
from datetime import timedelta

def open_window_alerts(config, readings, now, minutes=30):
    alerts=[]
    contacts={c for r in config["rooms"] for c in r.get("contacts", [])}
    for contact in sorted(contacts):
        state=readings.get(contact,{})
        changed=state.get("last_changed")
        if state.get("state")=="on" and changed is not None and now-changed>=timedelta(minutes=minutes):
            alerts.append({"code":"window_open_long","entity_id":contact})
    return alerts
