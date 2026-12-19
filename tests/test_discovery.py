import unittest
from custom_components.ha_heating_manager.discovery import is_temperature

class DiscoveryTests(unittest.TestCase):
    def test_temperature(self):
        self.assertTrue(is_temperature({"device_class":"temperature","unit_of_measurement":"°C"}))
    def test_missing_class(self):
        self.assertTrue(is_temperature({"unit_of_measurement":"°C"}))
    def test_fahrenheit(self):
        self.assertTrue(is_temperature({"unit_of_measurement":"°F"}))
    def test_humidity(self):
        self.assertFalse(is_temperature({"device_class":"humidity","unit_of_measurement":"%"}))
    def test_missing_unit(self):
        self.assertFalse(is_temperature({"device_class":"temperature"}))
