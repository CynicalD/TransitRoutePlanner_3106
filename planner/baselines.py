"""Two simple planners we compare ours against. Both only look at times and ignore risk."""
from planner.simulate import ride


def schedule_pick(candidates):
    """The route with the earliest scheduled arrival, which is what a timetable-only planner picks.

    Ties go to the route with fewer legs (fewer transfers). Returns None if there are no candidates.
    """
    if not candidates:
        return None
    return min(candidates, key=lambda route: (route.arrival, len(route.legs)))


def expected_arrival(tt, route, avg_delay):
    """When you'd reach the end of route on an average morning, where every route runs its average delay.

    avg_delay maps a route name to its average minutes late, e.g. {"Line 2": 1.5, "98": 3.0}.
    Transfers are checked as usual, so a late first bus can make you miss the second one.
    """
    return ride(tt, route, avg_delay)


def average_delay_pick(tt, candidates, avg_delay):
    """The route with the earliest expected_arrival. Same tie rule and empty case as schedule_pick."""
    if not candidates:
        return None
    return min(candidates, key=lambda route: (expected_arrival(tt, route, avg_delay), len(route.legs)))
