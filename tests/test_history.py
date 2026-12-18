import unittest
from datetime import datetime, timezone, timedelta
from custom_components.ha_heating_manager.history import PreviewHistory

class HistoryTests(unittest.TestCase):
    def test_sample_interval(self):
        h=PreviewHistory(); t=datetime.now(timezone.utc)
        r={"room":{"actual_temperature":19,"temperature":21}}
        h.record(t,r); h.record(t+timedelta(minutes=1),r)
        self.assertEqual(len(h.export("room")),1)
        h.record(t+timedelta(minutes=5),r)
        self.assertEqual(len(h.export("room")),2)
    def test_retention_and_removal(self):
        h=PreviewHistory(); t=datetime.now(timezone.utc)
        r={"room":{"actual_temperature":19,"temperature":21}}
        h.record(t,r); h.record(t+timedelta(days=8),r)
        self.assertEqual(len(h.export("room")),1)
        h.record(t+timedelta(days=8),{})
        self.assertEqual(h.export("room"),[])
