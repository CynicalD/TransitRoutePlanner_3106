"""Rides a route through a morning's delays, and scores a route by how often it arrived on time in the past."""
from planner.delay_model import posterior
from planner.search import INF, TRANSFER_MIN


def next_trip(tt, route, board, alight, earliest):
    """Scheduled (departure, arrival) of the first trip of route from board to alight leaving at or after earliest."""
    for dep, trip_id, i in tt.departures.get(board, []):
        if dep < earliest or tt.route_of[trip_id] != route:
            continue
        for station, arr, _ in tt.trips[trip_id][i + 1:]:
            if station == alight:
                return dep, arr
    return None


def ride(tt, route, delays):
    """When you actually reach the end of route on a morning with these delays (INF if a connection never comes).

    You're at the first stop on time. After each leg you need TRANSFER_MIN minutes to change.
    If the planned trip has already left, you wait for the next trip of the same route.
    """
    arrival = None
    for leg in route.legs:
        delay = delays.get(leg.route, 0)
        ready = leg.board_time if arrival is None else arrival + TRANSFER_MIN
        if leg.board_time + delay >= ready:
            arrival = leg.alight_time + delay
        else:
            trip = next_trip(tt, leg.route, leg.board_station, leg.alight_station, ready - delay)
            if trip is None:
                return INF
            arrival = trip[1] + delay
    return arrival


def on_time_rate(tt, route, mornings, deadline):
    """Share of these mornings on which the route reached the end by the deadline."""
    return sum(ride(tt, route, m.delays) <= deadline for m in mornings) / len(mornings)


def p_on_time(tt, route, model, alert, deadline):
    """P(arrive by the deadline | today's evidence).

    Each kind of morning's on-time rate, weighted by how likely that kind is today. Riding whole
    past mornings keeps delays on the same morning linked, instead of treating each leg separately.
    """
    return sum(p * on_time_rate(tt, route, model.mornings[kind], deadline)
               for kind, p in posterior(model, alert).items())
