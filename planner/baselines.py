"""Two simple planners we compare ours against. Both only look at times and ignore risk."""
from planner.simulate import ride


def schedule_pick(candidates):
    """The route with the earliest scheduled arrival, which is what a timetable-only planner picks.

    Ties go to the route with fewer legs (fewer transfers). Returns None if there are no candidates.
    """
    # TODO
    # 1. If candidates is empty, return None.
    # 2. Return the route with the smallest (route.arrival, len(route.legs)).
    #    Hint: min() takes a key function, the same way sorted() does.
    raise NotImplementedError("schedule_pick: follow steps 1-2")


def expected_arrival(tt, route, avg_delay):
    """When you'd reach the end of route on an average morning, where every route runs its average delay.

    avg_delay maps a route name to its average minutes late, e.g. {"Line 2": 1.5, "98": 3.0}.
    Transfers are checked as usual, so a late first bus can make you miss the second one.
    """
    # TODO: one line. ride(tt, route, delays) in planner/simulate.py already rides a route through
    #       a morning's delays and returns the arrival time. Call it with avg_delay as the delays.
    raise NotImplementedError("expected_arrival: see the TODO")


def average_delay_pick(tt, candidates, avg_delay):
    """The route with the earliest expected_arrival. Same tie rule and empty case as schedule_pick."""
    # TODO: same as schedule_pick, but compare expected_arrival(tt, route, avg_delay) instead of route.arrival.
    raise NotImplementedError("average_delay_pick: see schedule_pick")
