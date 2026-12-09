"""Experiments E1-E4 on synthetic mornings. Prints the tables and saves them, with figures, to experiments/results/.

Run from the repo root: python -m experiments.run
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # write image files, no window
import matplotlib.pyplot as plt

from planner.baselines import average_delay_pick, schedule_pick
from planner.delay_model import average_delays, fit
from planner.generator import SETTINGS, make_mornings
from planner.gtfs_static import load_extract, to_minutes
from planner.search import Timetable, find_candidates
from planner.simulate import p_on_time, ride

TRIPS = [("SOUTH KEYS", "08:00", "08:35"), ("SOUTH KEYS", "09:30", "10:05"),
         ("SOUTH KEYS", "11:00", "11:35"), ("PARLIAMENT ~ PARLEMENT", "08:00", "08:35")]
N_TRAIN, N_TEST = 200, 2000
TRAIN_SEED, TEST_SEED = 1, 2
PLANNERS = ("schedule", "average delay", "ours")
RESULTS = Path("experiments/results")


def search_trips(tt):
    """(label, deadline, candidate routes) per trip. The timetable never changes, so search once."""
    goal = tt.station_id("CARLETON")
    trips = []
    for origin, leave, deadline in TRIPS:
        end = to_minutes(deadline + ":00")
        candidates = find_candidates(tt, tt.station_id(origin), goal, to_minutes(leave + ":00"), end, k=4)
        trips.append((f"{origin.split(' ~ ')[0].title()} {leave}, class {deadline}", end, candidates))
    return trips


def evaluate(tt, trips, train, test):
    """Ride each planner's pick through every test morning.

    Returns {trip label: {planner: on-time rate}} and our (predicted chance, made it) pairs.
    Each planner learns only from train; on a test morning ours sees only whether an alert was posted.
    """
    model, avg = fit(train), average_delays(train)
    table, predictions = {}, []
    for label, deadline, candidates in trips:
        ours = {}
        for alert in (False, True):
            ours[alert] = max(((p_on_time(tt, r, model, alert, deadline), r) for r in candidates),
                              key=lambda pr: pr[0])
        fixed = {"schedule": schedule_pick(candidates), "average delay": average_delay_pick(tt, candidates, avg)}
        made = dict.fromkeys(PLANNERS, 0)
        for m in test:
            p, pick = ours[m.alert]
            ok = ride(tt, pick, m.delays) <= deadline
            made["ours"] += ok
            predictions.append((p, ok))
            for name, route in fixed.items():
                made[name] += ride(tt, route, m.delays) <= deadline
        table[label] = {name: made[name] / len(test) for name in PLANNERS}
    return table, predictions


def overall(table):
    return {name: sum(row[name] for row in table.values()) / len(table) for name in PLANNERS}


def save(name, header, rows):
    with open(RESULTS / f"{name}.csv", "w", newline="") as f:
        csv.writer(f).writerows([header, *rows])
    print(f"\n## {name}\n")
    print("| " + " | ".join(header) + " |")
    print("|" + "---|" * len(header))
    for row in rows:
        print("| " + " | ".join(f"{x:.3f}" if isinstance(x, float) else str(x) for x in row) + " |")


def e1_e2(tt, trips):
    """E1: on-time rate per planner. E2: are our percentages honest (calibration, Brier score)?"""
    train, test = make_mornings(N_TRAIN, TRAIN_SEED), make_mornings(N_TEST, TEST_SEED)
    table, predictions = evaluate(tt, trips, train, test)
    alert_table, _ = evaluate(tt, trips, train, [m for m in test if m.alert])
    rows = [[label, *row.values()] for label, row in table.items()]
    rows.append(["All trips", *overall(table).values()])
    rows.append(["All trips, alert mornings only", *overall(alert_table).values()])
    save("e1_on_time", ["Trip", *PLANNERS], rows)

    groups = {}
    for p, ok in predictions:
        groups.setdefault(round(p, 2), []).append(ok)
    rows = [[p, len(oks), sum(oks) / len(oks)] for p, oks in sorted(groups.items())]
    save("e2_calibration", ["Predicted chance", "Mornings", "Actually on time"], rows)
    brier = sum((p - ok) ** 2 for p, ok in predictions) / len(predictions)
    print(f"\nBrier score: {brier:.3f} (0 is perfect; always saying 50% scores 0.25)")

    fig, ax = plt.subplots(figsize=(4.5, 4.5))
    ax.plot([0, 1], [0, 1], linestyle="--", color="grey", label="perfectly honest")
    ax.scatter([r[0] for r in rows], [r[2] for r in rows], s=[max(10, r[1] / 10) for r in rows], label="our predictions")
    ax.set(xlabel="Predicted chance of being on time", ylabel="Share actually on time",
           title=f"E2: calibration (Brier {brier:.3f})", xlim=(0, 1), ylim=(0, 1))
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(RESULTS / "e2_calibration.png", dpi=150)


def e3(tt, trips, sizes=(10, 25, 50, 100, 200), seeds=range(5)):
    """E3: how many past mornings does our planner need? Averaged over 5 different histories per size."""
    test = make_mornings(N_TEST, TEST_SEED)
    rows = []
    for n in sizes:
        runs = [overall(evaluate(tt, trips, make_mornings(n, 100 + s), test)[0]) for s in seeds]
        rows.append([n, *(sum(r[name] for r in runs) / len(runs) for name in PLANNERS)])
    save("e3_history", ["Past mornings", *PLANNERS], rows)
    plot_lines(rows, "Past mornings learned from", "E3: how much history is needed", "e3_history.png")


def e4(tt, trips, rates=(0.02, 0.05, 0.10, 0.15, 0.20)):
    """E4: when does our planner help? Sweep how often the O-Train is disrupted."""
    rows = []
    for rate in rates:
        settings = dict(SETTINGS, p_disrupted=rate)
        train = make_mornings(N_TRAIN, TRAIN_SEED, settings)
        test = make_mornings(N_TEST, TEST_SEED, settings)
        result = overall(evaluate(tt, trips, train, test)[0])
        rows.append([rate, *result.values(), result["ours"] - result["schedule"]])
    save("e4_disruption_sweep", ["Disrupted share", *PLANNERS, "Gain over schedule"], rows)
    plot_lines([r[:-1] for r in rows], "Share of mornings the O-Train is disrupted",
               "E4: gain grows with disruption", "e4_disruption_sweep.png")


def plot_lines(rows, xlabel, title, filename):
    fig, ax = plt.subplots(figsize=(5.5, 4))
    for i, name in enumerate(PLANNERS, start=1):
        ax.plot([r[0] for r in rows], [r[i] for r in rows], marker="o", label=name)
    ax.set(xlabel=xlabel, ylabel="Share of mornings on time", title=title)
    ax.legend()
    fig.tight_layout()
    fig.savefig(RESULTS / filename, dpi=150)


def main():
    RESULTS.mkdir(parents=True, exist_ok=True)
    tt = Timetable(load_extract("data/static/timetable.csv"))
    trips = search_trips(tt)
    print("# Results (source: synthetic mornings; timetable: real)")
    e1_e2(tt, trips)
    e3(tt, trips)
    e4(tt, trips)


if __name__ == "__main__":
    main()
