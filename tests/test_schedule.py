# -*- encoding: utf-8 -*-
import unittest
from datetime import datetime

from webui import anchors, bridge


class ScheduleBridgeTests(unittest.TestCase):
    def test_disabled_or_missing_is_always_active(self):
        now = datetime(2026, 12, 26, 3, 15)
        self.assertTrue(bridge.schedule_matches(None, now))
        self.assertTrue(bridge.schedule_matches({}, now))
        self.assertTrue(bridge.schedule_matches({'enabled': False, 'windows': [{'start': '09:00', 'end': '10:00'}]}, now))

    def test_regular_window(self):
        sched = {
            'enabled': True,
            'windows': [{'start': '09:00', 'end': '12:00'}],
            'weekdays': [1, 2, 3, 4, 5, 6, 7],
        }
        self.assertTrue(bridge.schedule_matches(sched, datetime(2026, 12, 28, 9, 0)))   # inclusive start
        self.assertTrue(bridge.schedule_matches(sched, datetime(2026, 12, 28, 11, 59)))
        self.assertFalse(bridge.schedule_matches(sched, datetime(2026, 12, 28, 12, 0)))  # exclusive end
        self.assertFalse(bridge.schedule_matches(sched, datetime(2026, 12, 28, 8, 59)))

    def test_overnight_window_with_weekday(self):
        # 2026-12-28 is Monday (weekday=1), 2026-12-29 is Tuesday (weekday=2)
        sched = {
            'enabled': True,
            'windows': [{'start': '22:00', 'end': '02:00'}],
            'weekdays': [1],
        }
        self.assertFalse(bridge.schedule_matches(sched, datetime(2026, 12, 28, 21, 59)))
        self.assertTrue(bridge.schedule_matches(sched, datetime(2026, 12, 28, 22, 0)))
        self.assertTrue(bridge.schedule_matches(sched, datetime(2026, 12, 29, 1, 59)))  # belongs to Monday
        self.assertFalse(bridge.schedule_matches(sched, datetime(2026, 12, 29, 2, 0)))
        self.assertFalse(bridge.schedule_matches(sched, datetime(2026, 12, 29, 23, 0)))

    def test_multiple_windows(self):
        sched = {
            'enabled': True,
            'windows': [
                {'start': '09:00', 'end': '10:30'},
                {'start': '20:00', 'end': '21:30'},
            ],
            'weekdays': [1, 2, 3, 4, 5, 6, 7],
        }
        self.assertTrue(bridge.schedule_matches(sched, datetime(2026, 12, 28, 9, 45)))
        self.assertFalse(bridge.schedule_matches(sched, datetime(2026, 12, 28, 15, 0)))
        self.assertTrue(bridge.schedule_matches(sched, datetime(2026, 12, 28, 20, 15)))

    def test_same_start_and_end_means_full_day(self):
        sched = {
            'enabled': True,
            'windows': [{'start': '08:00', 'end': '08:00'}],
            'weekdays': [6],  # Saturday
        }
        self.assertTrue(bridge.schedule_matches(sched, datetime(2026, 12, 26, 15, 0)))   # Saturday
        self.assertFalse(bridge.schedule_matches(sched, datetime(2026, 12, 27, 15, 0)))  # Sunday


class ScheduleValidationTests(unittest.TestCase):
    def test_normalize_valid_and_dedup(self):
        out = anchors.normalize_schedule({
            'enabled': True,
            'windows': [{'start': '9:00', 'end': '12:00'}, {'start': '09:00', 'end': '12:00'}],
            'weekdays': [5, 1, 5],
        })
        self.assertEqual(out['windows'], [{'start': '09:00', 'end': '12:00'}])
        self.assertEqual(out['weekdays'], [1, 5])

    def test_normalize_invalid_cases(self):
        with self.assertRaises(ValueError):
            anchors.normalize_schedule({'enabled': True, 'windows': [], 'weekdays': [1]})
        with self.assertRaises(ValueError):
            anchors.normalize_schedule({'enabled': True, 'windows': [{'start': '25:00', 'end': '01:00'}]})
        with self.assertRaises(ValueError):
            anchors.normalize_schedule({'enabled': True, 'windows': [{'start': '09:00', 'end': '10:00'}], 'weekdays': []})


if __name__ == '__main__':
    unittest.main()
