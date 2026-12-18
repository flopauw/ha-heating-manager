import unittest
from datetime import datetime, timedelta, timezone
from custom_components.ha_heating_manager.engine import Slot, WindowRule, decide

class EngineTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 18, 14, tzinfo=timezone.utc)
        self.base = dict(room='office', now=self.now, slots=(Slot(frozenset(range(7)), 0, 900, 22), Slot(frozenset(range(7)), 900, 1440, 16)), fallback=16, rules=(WindowRule(frozenset({'bedroom','bath'}), frozenset({'office'})),))
    def test_schedule(self):
        self.assertEqual(decide(**self.base).temperature,22)
    def test_multiple_windows(self):
        for contacts in ({'bath','bedroom'},{'bath'},{'bedroom'}):
            self.assertEqual(decide(**self.base,open_contacts=frozenset(contacts)).reason,'window')
    def test_exception(self):
        self.assertEqual(decide(**self.base,open_contacts=frozenset({'guest_wc'})).temperature,22)
    def test_resume_current_slot(self):
        self.assertEqual(decide(**(self.base | {'now': self.now+timedelta(hours=2)})).temperature,16)
    def test_override_expires(self):
        self.assertEqual(decide(**self.base,open_contacts=frozenset({'bath'}),manual=23,override_until=self.now+timedelta(minutes=1)).reason,'confirmed_override')
        self.assertEqual(decide(**self.base,open_contacts=frozenset({'bath'}),manual=23,override_until=self.now).reason,'window')
    def test_off(self):
        self.assertEqual(decide(**self.base,open_contacts=frozenset({'bath'}),pause_temperature=None).mode,'off')
    def test_vacation(self):
        self.assertEqual(decide(**self.base,vacation=15,manual=23).temperature,15)
    def test_overlap(self):
        with self.assertRaises(ValueError):
            decide(**(self.base | {'slots': self.base['slots']*2}))

if __name__ == '__main__': unittest.main()
