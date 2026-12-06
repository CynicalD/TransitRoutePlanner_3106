"""Finds candidate routes on the scheduled timetable with A* search."""
import heapq
import itertools
from dataclasses import dataclass

from planner.gtfs_static import to_minutes

TRANSFER_MIN = 2     # minutes needed to change vehicles at a station
LOOKAHEAD_MIN = 60   # only board trips leaving within this many minutes
INF = float("inf")


@dataclass(frozen=True)
class Leg:
    """One ride: board a trip at a station, get off at a later station. Times are minutes after midnight."""
    trip_id: str
    route: str
    board_station: str
    board_time: float
    alight_station: str
    alight_time: float


@dataclass
class Route:
    legs: list

    @property
    def departure(self):
        return self.legs[0].board_time

    @property
    def arrival(self):
        return self.legs[-1].alight_time

    def pattern(self):
        """Which routes and where you change, ignoring the exact trips: ('Line 2',) or ('98', '48')."""
        return tuple((leg.route, leg.alight_station) for leg in self.legs)

    def describe(self, timetable):
        parts = [f"{leg.route} {clock(leg.board_time)} {timetable.names[leg.board_station].title()}"
                 f" → {clock(leg.alight_time)} {timetable.names[leg.alight_station].title()}"
                 for leg in self.legs]
        return " | ".join(parts)


def clock(minutes):
    return f"{int(minutes // 60):02d}:{int(minutes % 60):02d}"


class Timetable:
    """The scheduled trips, indexed so we can ask "what leaves this station after time t?"."""

    def __init__(self, rows):
        self.trips = {}       # trip_id -> [(station_id, arrival, departure), ...] in stop order
        self.route_of = {}    # trip_id -> route name, e.g. "98"
        self.names = {}       # station_id -> station name
        for r in sorted(rows, key=lambda r: (r["trip_id"], int(r["stop_sequence"]))):
            self.trips.setdefault(r["trip_id"], []).append(
                (r["station_id"], to_minutes(r["arrival"]), to_minutes(r["departure"])))
            self.route_of[r["trip_id"]] = r["route"]
            self.names[r["station_id"]] = r["station_name"]

        routes_at = {}
        for trip_id, stops in self.trips.items():
            for station, _, _ in stops:
                routes_at.setdefault(station, set()).add(self.route_of[trip_id])
        # Only get off where another of our routes stops, otherwise there's nothing to change to.
        self.transfer_points = {s for s, routes in routes_at.items() if len(routes) > 1}

        self.departures = {}  # station_id -> [(departure, trip_id, index of that stop in the trip)], by time
        for trip_id, stops in self.trips.items():
            for i, (station, _, dep) in enumerate(stops[:-1]):
                self.departures.setdefault(station, []).append((dep, trip_id, i))
        for deps in self.departures.values():
            deps.sort()

    def station_id(self, name):
        for station, station_name in self.names.items():
            if station_name.lower() == name.lower():
                return station
        raise KeyError(f"no station named {name!r}")


def successors(tt, station, time, last_trip, goal):
    """Every leg you could take next from station at time.

    Board any trip leaving within LOOKAHEAD_MIN (after a TRANSFER_MIN buffer if you just got off
    another trip), never the same route twice in a row, and get off at a transfer point or the goal.
    """
    ready = time if last_trip is None else time + TRANSFER_MIN
    last_route = tt.route_of.get(last_trip)
    for dep, trip_id, i in tt.departures.get(station, []):
        if dep > time + LOOKAHEAD_MIN:
            break
        if dep < ready or tt.route_of[trip_id] == last_route:
            continue
        for later_station, arr, _ in tt.trips[trip_id][i + 1:]:
            if later_station in tt.transfer_points or later_station == goal:
                yield Leg(trip_id, tt.route_of[trip_id], station, dep, later_station, arr)


def min_ride_to(tt, goal):
    """The heuristic h: for every station, the fastest scheduled ride to goal, ignoring waits and transfers.

    Real trips also wait and transfer, so the true remaining time is never less than h (h is admissible).
    Computed with Dijkstra run backwards from the goal over the fastest hop between each pair of stops.
    """
    hops = {}  # station -> {previous station: fastest ride time}
    for stops in tt.trips.values():
        for (a, _, dep), (b, arr, _) in zip(stops, stops[1:]):
            hops.setdefault(b, {})
            hops[b][a] = min(hops[b].get(a, INF), arr - dep)

    h = {goal: 0.0}
    frontier = [(0.0, goal)]
    while frontier:
        dist, station = heapq.heappop(frontier)
        if dist > h[station]:
            continue
        for prev, ride in hops.get(station, {}).items():
            if dist + ride < h.get(prev, INF):
                h[prev] = dist + ride
                heapq.heappush(frontier, (dist + ride, prev))
    return h


def astar(tt, origin, goal, start_time, deadline, k=3):
    """Up to k routes from origin to goal leaving at or after start_time, earliest arrival first.

    State: (station, time, last_trip). g = the clock time you reach the station. f = g + h(station).
    A state whose f is past the deadline is pruned: even the best case would be late.

    TODO (Vedant): write the loop. It's the lecture's A*, with three differences:
      - a node is a state (station, time, last_trip), and its g is simply `time`;
      - don't stop at the first goal: keep going until k routes are found;
      - never push a state whose f is past the deadline (pruning).

    Each frontier entry is a tuple: (f, tiebreak, station, time, last_trip, path).
    Inside the while loop:
      1. Pop the entry with the smallest f:  f, _, station, time, last_trip, path = heapq.heappop(frontier)
      2. Goal test: if station == goal, append Route(path) to found and `continue`.
      3. Explored check: if (station, time, last_trip) is in explored, `continue`; otherwise add it.
      4. Expand: for each leg in successors(tt, station, time, last_trip, goal):
           f_next = leg.alight_time + h.get(leg.alight_station, INF)
           skip the leg if f_next > deadline
           else push (f_next, next(tiebreak), leg.alight_station, leg.alight_time, leg.trip_id, path + [leg])

    Done when `python -m unittest -v` passes all 5 tests.
    """
    h = min_ride_to(tt, goal)
    tiebreak = itertools.count()  # so heapq never has to compare two paths
    frontier = [(start_time + h.get(origin, INF), next(tiebreak), origin, start_time, None, [])]
    explored = set()
    found = []

    while frontier and len(found) < k:
        raise NotImplementedError("A* loop: follow steps 1-4 in the docstring")

    return found


def find_candidates(tt, origin, goal, start_time, deadline, k=3):
    """The k earliest-arriving routes with different patterns (different routes or transfer stations)."""
    seen, candidates = set(), []
    for route in astar(tt, origin, goal, start_time, deadline, k=50):
        if route.pattern() not in seen:
            seen.add(route.pattern())
            candidates.append(route)
        if len(candidates) == k:
            break
    return candidates
