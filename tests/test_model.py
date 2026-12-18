import unittest
from copy import deepcopy
from datetime import datetime, timezone
from custom_components.ha_heating_manager.model import validate_config
from custom_components.ha_heating_manager.preview import preview

def sample():
    return {"rooms": [{"id":"a","name":"Room A","thermostats":["climate.a"],"contacts":["binary_sensor.a"],"fallback":19,"pause_temperature":5,"slots":[],"persons":["person.a"],"away_slots":[{"weekdays":list(range(7)),"start":0,"end":1440,"temperature":16}]},
                      {"id":"b","name":"Room B","thermostats":["climate.b"],"contacts":["binary_sensor.b"],"fallback":20,"slots":[]}],
            "rules":[{"id":"vent","sources":["binary_sensor.a"],"targets":["a","b"]}]}

class ModelTests(unittest.TestCase):
    def test_valid(self):
        validate_config(sample())
    def test_duplicate_thermostat(self):
        c=sample(); c["rooms"][1]["thermostats"]=["climate.a"]
        with self.assertRaises(ValueError): validate_config(c)
    def test_invalid_target(self):
        c=sample(); c["rules"][0]["targets"]=["missing"]
        with self.assertRaises(ValueError): validate_config(c)
    def test_overlap(self):
        c=sample(); c["rooms"][0]["slots"]=[{"weekdays":[0],"start":0,"end":60,"temperature":20}]*2
        with self.assertRaises(ValueError): validate_config(c)
    def test_bad_temperature(self):
        c=sample(); c["rooms"][0]["fallback"]=float("nan")
        with self.assertRaises(ValueError): validate_config(c)
    def test_open_blocks_both(self):
        r=preview(sample(),{"binary_sensor.a":"on"},datetime.now(timezone.utc))
        self.assertEqual([r[k]["reason"] for k in ("a","b")],["window","window"])
    def test_unknown_contact(self):
        r=preview(sample(),{},datetime.now(timezone.utc))
        self.assertEqual(r["a"]["reason"],"window")
        self.assertTrue(r["a"]["warnings"])
    def test_presence(self):
        r=preview(sample(),{"binary_sensor.a":"off","person.a":"not_home"},datetime.now(timezone.utc))
        self.assertEqual(r["a"]["temperature"],16)
    def test_excluded_window(self):
        r=preview(sample(),{"binary_sensor.a":"off","binary_sensor.b":"on"},datetime.now(timezone.utc))
        self.assertEqual(r["b"]["temperature"],20)
