"""Checks A* on the two-route worked example and on the real Ottawa timetable. Run: python -m unittest -v"""
import unittest

from planner.gtfs_static import load_extract, to_minutes
from planner.search import Timetable, astar, find_candidates, min_ride_to


def stop(trip, route, seq, station, time):
    return {"trip_id": trip, "route": route, "stop_sequence": str(seq), "station_id": station,
            "station_name": station, "arrival": time, "departure": time}


# The worked example: home H, transfer stop T, Carleton C.
# Route A = Bus 1 then Bus 2 (tight 3-minute transfer). Route B = Bus 3, direct.
WORKED_EXAMPLE = [
    stop("b1", "Bus 1", 1, "H", "09:30:00"), stop("b1", "Bus 1", 2, "T", "09:45:00"),
    stop("b2", "Bus 2", 1, "T", "09:48:00"), stop("b2", "Bus 2", 2, "C", "10:00:00"),
    stop("b2_late", "Bus 2", 1, "T", "10:03:00"), stop("b2_late", "Bus 2", 2, "C", "10:15:00"),
    stop("b3", "Bus 3", 1, "H", "09:28:00"), stop("b3", "Bus 3", 2, "C", "10:01:00"),
]


class WorkedExample(unittest.TestCase):
    def setUp(self):
        self.tt = Timetable(WORKED_EXAMPLE)

    def test_heuristic_is_fastest_ride(self):
        h = min_ride_to(self.tt, "C")
        self.assertEqual(h["C"], 0)
        self.assertEqual(h["T"], 12)       # Bus 2: 9:48 -> 10:00
        self.assertEqual(h["H"], 27)       # Bus 1 + Bus 2 rides, 15 + 12, beats Bus 3's 33

    def test_finds_A_then_B(self):
        routes = astar(self.tt, "H", "C", to_minutes("09:20:00"), to_minutes("10:05:00"))
        self.assertEqual([[leg.route for leg in r.legs] for r in routes], [["Bus 1", "Bus 2"], ["Bus 3"]])
        self.assertEqual([r.arrival for r in routes], [to_minutes("10:00:00"), to_minutes("10:01:00")])

    def test_prunes_routes_past_the_deadline(self):
        # Missing Bus 2 means the 10:03, arriving 10:15: never returned with a 10:05 deadline.
        routes = astar(self.tt, "H", "C", to_minutes("09:20:00"), to_minutes("10:05:00"), k=10)
        self.assertTrue(all(r.arrival <= to_minutes("10:05:00") for r in routes))
        self.assertEqual(astar(self.tt, "H", "C", to_minutes("09:20:00"), to_minutes("09:59:00")), [])

    def test_respects_transfer_time(self):
        tight = [dict(s) for s in WORKED_EXAMPLE]
        tight[2]["arrival"] = tight[2]["departure"] = "09:46:00"  # Bus 2 leaves T 1 minute after Bus 1 arrives
        tight[3]["arrival"] = tight[3]["departure"] = "09:58:00"
        tt = Timetable(tight)
        routes = astar(tt, "H", "C", to_minutes("09:20:00"), to_minutes("10:05:00"))
        self.assertEqual([[leg.route for leg in r.legs] for r in routes], [["Bus 3"]])


class RealTimetable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tt = Timetable(load_extract("data/static/timetable.csv"))
        cls.south_keys = cls.tt.station_id("SOUTH KEYS")
        cls.carleton = cls.tt.station_id("CARLETON")

    def test_south_keys_to_carleton(self):
        routes = find_candidates(self.tt, self.south_keys, self.carleton,
                                 to_minutes("09:30:00"), to_minutes("10:05:00"))
        self.assertGreaterEqual(len(routes), 2)
        self.assertEqual(routes[0].legs[0].route, "Line 2")  # fastest on paper
        self.assertTrue(any(r.legs[0].route == "98" for r in routes))
        for r in routes:
            self.assertLessEqual(r.arrival, to_minutes("10:05:00"))
            self.assertGreaterEqual(r.departure, to_minutes("09:30:00"))


if __name__ == "__main__":
    unittest.main()
