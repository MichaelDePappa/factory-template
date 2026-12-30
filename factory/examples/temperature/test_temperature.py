import unittest

from temperature import fahrenheit


class TemperatureTests(unittest.TestCase):
    def test_freezing_point(self):
        self.assertEqual(fahrenheit(0), 32.0)

    def test_boiling_point(self):
        self.assertEqual(fahrenheit(100), 212.0)

    def test_negative(self):
        self.assertEqual(fahrenheit(-40), -40.0)
