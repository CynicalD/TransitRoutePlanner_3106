"""Checks the delay model and route scoring against both worked examples, number for number."""
import unittest

from planner.delay_model import fit, posterior
from planner.generator import Morning
from planner.gtfs_static import to_minutes
from planner.search import Leg, Route, Timetable
from planner.simulate import p_on_time
from tests.test_search import WORKED_EXAMPLE


def t(hhmm):
    return to_minutes(hhmm + ":00")


def repeat(*groups):
    """[(3, delays_a), (2, delays_b)] -> [delays_a, delays_a, delays_a, delays_b, delays_b]"""
    return [delays for count, delays in groups for _ in range(count)]


def build(kind, alerts, *columns):
    """Mornings of one kind. Each column lists one route's delays per morning; the first `alerts` mornings had an alert."""
    return [Morning(kind, i < alerts, {r: d for delays in row for r, d in delays.items()})
            for i, row in enumerate(zip(*columns))]


class WorkedExamples(unittest.TestCase):
    def test_part_1_tight_transfer(self):
        tt = Timetable(WORKED_EXAMPLE)
        a = Route([Leg("b1", "Bus 1", "H", t("09:30"), "T", t("09:45")),
                   Leg("b2", "Bus 2", "T", t("09:48"), "C", t("10:00"))])
        b = Route([Leg("b3", "Bus 3", "H", t("09:28"), "C", t("10:01"))])
        missed = {"Bus 1": 5, "Bus 2": 0}   # next Bus 2 is the 10:03, arriving 10:15
        made = {"Bus 1": 0, "Bus 2": 0}
        made_late = {"Bus 1": 0, "Bus 2": 6}
        bad = build("bad", 5, repeat((12, missed), (4, made), (4, made_late)),
                    repeat((11, {"Bus 3": 0}), (9, {"Bus 3": 5})))
        fine = build("fine", 5, repeat((2, missed), (76, made), (2, made_late)),
                     repeat((66, {"Bus 3": 0}), (14, {"Bus 3": 5})))
        model = fit(bad + fine, alpha=0)

        def score(route, alert):
            return p_on_time(tt, route, model, alert, t("10:05"))

        self.assertAlmostEqual(score(a, None), 0.80)    # history only: A wins
        self.assertAlmostEqual(score(b, None), 0.77)
        self.assertAlmostEqual(posterior(model, True)["bad"], 0.50)
        self.assertAlmostEqual(score(a, True), 0.575)   # with the evidence: B wins
        self.assertAlmostEqual(score(b, True), 0.6875)

    def test_part_2_line_2_vs_bus(self):
        line_2 = Route([Leg("l2", "Line 2", "SOUTH KEYS", t("08:04"), "CARLETON", t("08:17"))])
        bus = Route([Leg("98", "98", "SOUTH KEYS", t("08:06"), "BILLINGS BRIDGE", t("08:12")),
                     Leg("48", "48", "BILLINGS BRIDGE", t("08:14"), "CARLETON", t("08:27"))])
        on_time, late = {"98": 0, "48": 0}, {"98": 0, "48": 20}
        disrupted = build("disrupted", 16, repeat((6, {"Line 2": 0}), (14, {"Line 2": 30})),
                          repeat((16, on_time), (4, late)))
        normal = build("normal", 9, repeat((171, {"Line 2": 0}), (9, {"Line 2": 30})),
                       repeat((153, on_time), (27, late)))
        model = fit(disrupted + normal, alpha=0)

        def score(route, alert):
            return p_on_time(Timetable([]), route, model, alert, t("08:35"))

        self.assertAlmostEqual(score(line_2, None), 0.885)   # history only: Line 2 wins
        self.assertAlmostEqual(score(bus, None), 0.845)
        self.assertAlmostEqual(posterior(model, True)["disrupted"], 0.64)
        self.assertAlmostEqual(score(line_2, True), 0.534)   # with an alert: the bus wins
        self.assertAlmostEqual(score(bus, True), 0.818)


if __name__ == "__main__":
    unittest.main()
