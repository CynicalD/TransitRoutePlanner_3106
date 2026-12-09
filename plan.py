"""Ranks routes to Carleton by the chance of arriving before class, next to what the two simple planners pick.

Example: python plan.py "SOUTH KEYS" 08:00 08:35 --alert
"""
import argparse

from planner.baselines import average_delay_pick, schedule_pick
from planner.delay_model import average_delays, fit, posterior
from planner.generator import make_mornings
from planner.gtfs_static import load_extract, to_minutes
from planner.search import Timetable, find_candidates
from planner.simulate import p_on_time

GOAL = "CARLETON"


def short(tt, route):
    """'98 → Billings Bridge → 48' style summary: the routes and where you change."""
    parts = [route.legs[0].route]
    for leg in route.legs[1:]:
        parts += [tt.name(leg.board_station), leg.route]
    return " → ".join(parts)


def main():
    parser = argparse.ArgumentParser(description="Rank routes to Carleton by the chance of arriving on time.")
    parser.add_argument("origin", help='station name such as "SOUTH KEYS", or a stop ID such as 6018')
    parser.add_argument("leave_after", help="earliest departure, HH:MM")
    parser.add_argument("deadline", help="when class starts, HH:MM")
    parser.add_argument("--alert", action="store_true", help="an O-Train delay alert is posted this morning")
    parser.add_argument("--history", type=int, default=200, help="past mornings to learn from (synthetic)")
    args = parser.parse_args()

    tt = Timetable(load_extract("data/static/timetable.csv"))
    try:
        origin = args.origin if args.origin in tt.names else tt.station_id(args.origin)
    except KeyError:
        parser.error(f"unknown station or stop ID {args.origin!r}")
    start, deadline = to_minutes(args.leave_after + ":00"), to_minutes(args.deadline + ":00")
    candidates = find_candidates(tt, origin, tt.station_id(GOAL), start, deadline, k=4)
    print(f"{tt.name(origin)} → Carleton, leaving after {args.leave_after}, class at {args.deadline}")
    if not candidates:
        print("No route reaches Carleton by then.")
        return

    history = make_mornings(args.history, seed=1)
    model = fit(history)
    p_disrupted = posterior(model, args.alert).get("disrupted", 0)
    print(f"Learned from {len(history)} synthetic past mornings. O-Train alert: {'yes' if args.alert else 'no'}"
          f" → P(disrupted) = {p_disrupted:.2f}\n")

    scored = sorted(((p_on_time(tt, r, model, args.alert, deadline), r) for r in candidates),
                    key=lambda pr: -pr[0])
    chance = {id(r): p for p, r in scored}
    print(" On time  Route")
    for p, route in scored:
        print(f"   {p:4.0%}   {route.describe(tt)}")

    schedule = schedule_pick(candidates)
    average = average_delay_pick(tt, candidates, average_delays(history))
    print(f"\nOur pick:              {short(tt, scored[0][1])} ({scored[0][0]:.0%})")
    print(f"Schedule planner:      {short(tt, schedule)} ({chance[id(schedule)]:.0%})")
    print(f"Average-delay planner: {short(tt, average)} ({chance[id(average)]:.0%})")


if __name__ == "__main__":
    main()
