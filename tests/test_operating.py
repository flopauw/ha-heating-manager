import unittest
from datetime import datetime, timezone, timedelta
from custom_components.ha_heating_manager.operating import room_temperature, new_hold, active_modes, validate_operation
from test_model import sample

class OperatingTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,18,14,tzinfo=timezone.utc)
        self.room=sample()["rooms"][0]
    def test_external(self):
        self.room["sensor"]="sensor.room"
        self.assertEqual(room_temperature(self.room,{"sensor.room":{"state":"20.2","unit":"°C"}})[:2],(20.2,"external"))
    def test_fallback(self):
        self.room["sensor"]="sensor.room"
        v,source,w=room_temperature(self.room,{"climate.a":{"state":"heat","current_temperature":68,"unit":"°F"}})
        self.assertEqual((v,source),(20,"internal"))
        self.assertIn("external_sensor_unavailable",w)
    def test_missing(self):
        self.assertIsNone(room_temperature(self.room,{})[0])
    def test_duration(self):
        self.room["hold"]=new_hold(self.room,self.now,"duration",22,60)
        self.assertEqual(active_modes({},self.room,self.now)[0],22)
        self.assertIsNone(active_modes({},self.room,self.now+timedelta(hours=1))[0])
    def test_permanent(self):
        self.room["hold"]=new_hold(self.room,self.now,"permanent",21)
        self.assertEqual(active_modes({},self.room,self.now+timedelta(days=20))[0],21)
    def test_next_phase(self):
        self.room["slots"]=[{"weekdays":[4],"start":900,"end":1200,"temperature":20}]
        self.room["hold"]=new_hold(self.room,self.now,"next_phase",22)
        self.assertEqual(self.room["hold"]["expires"],"2026-12-18T15:00:00+00:00")
    def test_vacation_inclusive(self):
        c={"vacation":{"start":"2026-12-18","end":"2026-12-19","temperature":16}}
        self.assertEqual(active_modes(c,self.room,self.now)[1],16)
        self.assertIsNone(active_modes(c,self.room,self.now+timedelta(days=2))[1])
    def test_override_limit(self):
        c=sample(); c["rooms"][0]["hold"]=new_hold(self.room,self.now,"permanent",22,override=True)
        validate_operation(c)
        c["rooms"][0]["hold"]["override_until"]=(self.now+timedelta(hours=3)).isoformat()
        with self.assertRaises(ValueError): validate_operation(c)
