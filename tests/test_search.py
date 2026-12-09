"""Checks A* on the two-route worked example and on three real trips to Carleton. Run: python -m unittest -v"""
import unittest

from planner.gtfs_static import load_extract, to_minutes
from planner.search import Timetable, astar, find_candidates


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

    def test_finds_A_then_B(self):
        routes = astar(self.tt, "H", "C", to_minutes("09:20:00"), to_minutes("10:05:00"))
        self.assertEqual([[leg.route for leg in r.legs] for r in routes], [["Bus 1", "Bus 2"], ["Bus 3"]])
        self.assertEqual([r.arrival for r in routes], [to_minutes("10:00:00"), to_minutes("10:01:00")])

    def test_prunes_routes_past_the_deadline(self):
        # Missing Bus 2 means the 10:03, arriving 10:15: never returned with a 10:05 deadline.
        routes = astar(self.tt, "H", "C", to_minutes("09:20:00"), to_minutes("10:05:00"), k=10)
        self.assertTrue(all(r.arrival <= to_minutes("10:05:00") for r in routes))
        self.assertEqual(astar(self.tt, "H", "C", to_minutes("09:20:00"), to_minutes("09:59:00")), [])


class RealTimetable(unittest.TestCase):
    """Fastest route to an 8:35 class: no transfer, a train-to-train transfer, a bus-to-bus transfer."""

    @classmethod
    def setUpClass(cls):
        cls.tt = Timetable(load_extract("data/static/timetable.csv"))
        cls.carleton = cls.tt.station_id("CARLETON")

    def fastest(self, origin, leave_after):
        """(routes ridden, stations where you change) for the first route A* finds."""
        routes = find_candidates(self.tt, origin, self.carleton, to_minutes(leave_after), to_minutes("08:35:00"))
        legs = routes[0].legs
        return [leg.route for leg in legs], [self.tt.names[leg.alight_station] for leg in legs[:-1]]

    def test_south_keys_direct(self):
        # Line 2 08:04 -> 08:17
        self.assertEqual(self.fastest(self.tt.station_id("SOUTH KEYS"), "08:00:00"), (["Line 2"], []))

    def test_parliament_train_to_train(self):
        # Line 1 08:03 -> Bayview 08:09, Line 2 08:19 -> 08:27
        self.assertEqual(self.fastest(self.tt.station_id("PARLIAMENT ~ PARLEMENT"), "08:00:00"),
                         (["Line 1", "Line 2"], ["BAYVIEW"]))

    def test_hawthorne_bus_to_bus(self):
        # 98 07:37 -> Billings Bridge 08:12, 48 08:14 -> 08:27. Stop 6018 is the Hurdman-bound side of Hunt Club / Hawthorne
        self.assertEqual(self.fastest("6018", "07:30:00"), (["98", "48"], ["BILLINGS BRIDGE"]))


if __name__ == "__main__":
    unittest.main()
