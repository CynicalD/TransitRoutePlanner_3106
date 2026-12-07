"""Checks the two baseline planners on the worked example's routes. Run: python3 -m unittest tests.test_baselines -v"""
import unittest

from planner.baselines import average_delay_pick, expected_arrival, schedule_pick
from planner.gtfs_static import to_minutes
from planner.search import Leg, Route


def leg(trip, route, board, board_time, alight, alight_time):
    return Leg(trip, route, board, to_minutes(board_time), alight, to_minutes(alight_time))


# The worked example: Route A = Bus 1 then Bus 2, arrives 10:00. Route B = Bus 3 direct, arrives 10:01.
ROUTE_A = Route([leg("b1", "Bus 1", "H", "09:30:00", "T", "09:45:00"),
                 leg("b2", "Bus 2", "T", "09:48:00", "C", "10:00:00")])
ROUTE_B = Route([leg("b3", "Bus 3", "H", "09:28:00", "C", "10:01:00")])


class Baselines(unittest.TestCase):
    def test_schedule_picks_earliest_arrival(self):
        self.assertIs(schedule_pick([ROUTE_B, ROUTE_A]), ROUTE_A)

    def test_schedule_tie_goes_to_fewer_legs(self):
        direct = Route([leg("b4", "Bus 4", "H", "09:40:00", "C", "10:00:00")])
        self.assertIs(schedule_pick([ROUTE_A, direct]), direct)

    def test_expected_arrival_uses_last_leg(self):
        delays = {"Bus 1": 5, "Bus 2": 4}
        self.assertEqual(expected_arrival(ROUTE_A, delays), to_minutes("10:04:00"))  # Bus 1's 5 doesn't count
        self.assertEqual(expected_arrival(ROUTE_B, delays), to_minutes("10:01:00"))  # Bus 3 missing, so 0

    def test_late_last_bus_flips_the_pick(self):
        self.assertIs(average_delay_pick([ROUTE_A, ROUTE_B], {"Bus 2": 4, "Bus 3": 1}), ROUTE_B)  # 10:04 vs 10:02
