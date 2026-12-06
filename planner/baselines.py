"""Two simple planners we compare ours against. Both only look at times and ignore risk."""


def schedule_pick(candidates):
    """The route with the earliest scheduled arrival, which is what a timetable-only planner picks.

    Ties go to the route with fewer legs (fewer transfers). Returns None if there are no candidates.
    """
    # TODO
    # 1. If candidates is empty, return None.
    # 2. Return the route with the smallest (route.arrival, len(route.legs)).
    #    Hint: min() takes a key function, the same way sorted() does.
    raise NotImplementedError("schedule_pick: follow steps 1-2")


def expected_arrival(route, avg_delay):
    """Scheduled arrival plus the average delay of the last leg's route, in minutes after midnight.

    avg_delay maps a route name to its average minutes late, e.g. {"Line 2": 1.5, "98": 3.0}.
    A route missing from avg_delay counts as 0 minutes late.
    Delays on earlier legs are assumed to be absorbed by the wait at the transfer.
    """
    # TODO
    # 1. Take the last leg: route.legs[-1]. Its route name is .route
    # 2. Look that name up in avg_delay, with 0 as the default (dict.get).
    # 3. Return route.arrival plus that delay.
    raise NotImplementedError("expected_arrival: follow steps 1-3")


def average_delay_pick(candidates, avg_delay):
    """The route with the earliest expected_arrival. Same tie rule and empty case as schedule_pick."""
    # TODO: same as schedule_pick, but compare expected_arrival(route, avg_delay) instead of route.arrival.
    raise NotImplementedError("average_delay_pick: see schedule_pick")
