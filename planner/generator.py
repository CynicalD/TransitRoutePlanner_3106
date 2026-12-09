"""Makes synthetic weekday mornings: the kind of morning, whether an alert was posted, and how late each route ran."""
import random
from dataclasses import dataclass

from planner.gtfs_static import ROUTES

TRAINS = ("Line 1", "Line 2")

# Fixed before comparing planners. Values marked "assumption" are swept in the experiments, never tuned to win.
SETTINGS = {
    "p_disrupted": 0.10,                                # O-Train disrupted on 10% of mornings (assumption, swept 2-20%)
    "p_alert": {"disrupted": 0.80, "normal": 0.05},     # alert posted before you leave (assumption)
    "p_late": {
        "train": {"disrupted": 0.80, "normal": 0.02},   # assumption, consistent with 97.2% service delivery
        "bus": {"disrupted": 0.40, "normal": 0.22},     # ~76% of buses on time overall (OC Transpo reports 74-77%)
    },
    "late_minutes": {"train": (15, 40), "bus": (5, 15)},
    "on_time_minutes": (0, 2),
}


@dataclass
class Morning:
    kind: str     # "normal" or "disrupted"
    alert: bool   # an O-Train alert was posted before departure: the only thing the planner sees
    delays: dict  # route name -> minutes late, the same for every trip of that route this morning


def make_mornings(n, seed, settings=SETTINGS):
    """n random mornings. The same seed always gives the same mornings."""
    rng = random.Random(seed)
    mornings = []
    for _ in range(n):
        kind = "disrupted" if rng.random() < settings["p_disrupted"] else "normal"
        alert = rng.random() < settings["p_alert"][kind]
        delays = {}
        for route in ROUTES.values():
            mode = "train" if route in TRAINS else "bus"
            late = rng.random() < settings["p_late"][mode][kind]
            low, high = settings["late_minutes"][mode] if late else settings["on_time_minutes"]
            delays[route] = rng.randint(low, high)
        mornings.append(Morning(kind, alert, delays))
    return mornings
