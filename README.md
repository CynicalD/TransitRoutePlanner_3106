# Ottawa transit planner: routing by the chance of arriving on time

A route planner for getting to Carleton University by OC Transpo before class starts. Trip planners usually rank routes by scheduled travel time. This one ranks them by the probability of arriving before a deadline, and it updates that probability when an O-Train delay alert is posted.

Project for COMP 3106 (Introduction to Artificial Intelligence), Carleton University, Fall 2026.

## Example

Leaving South Keys after 8:00 for an 8:35 class, on a morning with an O-Train alert:

```
$ python plan.py "SOUTH KEYS" 08:00 08:35 --alert
South Keys → Carleton, leaving after 08:00, class at 08:35
Learned from 200 synthetic past mornings. O-Train alert: yes → P(disrupted) = 0.75

 On time  Route
    56%   98 08:06 South Keys → 08:11 Heron | 111 08:20 Heron → 08:29 Carleton
    37%   Line 2 08:04 South Keys → 08:17 Carleton
    34%   98 08:06 South Keys → 08:12 Billings Bridge | 48 08:14 Billings Bridge → 08:27 Carleton
    23%   Line 2 08:04 South Keys → 08:13 Mooney's Bay | 111 08:19 Mooney's Bay → 08:29 Carleton

Our pick:              98 → Heron → 111 (56%)
Schedule planner:      Line 2 (37%)
Average-delay planner: Line 2 (37%)
```

Line 2 is the fastest route on the timetable. On a normal morning (no `--alert`) it has a 96% chance of making class, and all three planners take it. When an alert is posted, the model's belief that the O-Train is disrupted goes from 2% to 75%. Line 2 drops to 37%, and our planner switches to the bus. The two baselines only look at times, so they stay on the train.

## How it works

```
trip request ──► A* search ──► candidate routes ──► Bayesian scoring ──► ranked routes
                 (real timetable)                   (past mornings + today's alert)
```

**1. Candidate routes: A\* search** (`planner/search.py`). A state is (station, time, last trip ridden). The cost so far, g, is the clock time you reach the station. The heuristic h is the fastest possible remaining ride to Carleton, computed once with Dijkstra's algorithm run backwards from Carleton. It ignores waiting and transfers, so it never overestimates and A\* returns routes in order of arrival. A state whose f = g + h is after the deadline is pruned, because even its best case is late. The search doesn't stop at the first route. It keeps going until it has several routes that use different buses or transfer stations, because the point is to compare them.

**2. Delay model: Bayes' rule** (`planner/delay_model.py`). Each morning is either normal or disrupted for the O-Train. From past mornings, the model counts the prior P(disrupted) and how often an alert was posted on each kind of morning (the likelihood, with add-one smoothing). Today's evidence, alert or no alert, gives the posterior.

**3. Scoring** (`planner/simulate.py`). Each candidate is ridden through every past morning with that morning's delays. It takes 2 minutes to change vehicles, and if the next bus has already left you wait for the next trip of the same route. Then

P(on time) = Σ over kinds of morning of posterior(kind) × (share of past mornings of that kind on which the route made the deadline).

Replaying whole mornings keeps delays on the same morning linked. On a bad morning several legs run late together, which multiplying per-leg probabilities would miss.

**4. Baselines** (`planner/baselines.py`). The schedule planner takes the earliest scheduled arrival. The average-delay planner rides each route through one "average morning", where every route runs its average delay with transfers checked, and takes the earliest arrival.

## Data

| Data | Real or synthetic | Where |
|---|---|---|
| Timetable for six routes (Line 1, Line 2, 98, 48, 10, 111), weekday trips starting 6 AM to noon | Real, from OC Transpo's GTFS schedule | `data/static/timetable.csv` |
| Past and test mornings: kind of morning, alert, minutes late per route | Synthetic | `planner/generator.py` |
| Live trip-update snapshots, Nov 30 to Dec 4, 2026 | Real, collected but not used in the results | S3 bucket, not in the repo |

The delays are synthetic for three reasons:

- OC Transpo publishes live predictions but no history of when buses actually arrived.
- The O-Train isn't in OC Transpo's GTFS-Realtime feed (buses only), so train delays can't be observed even live.
- Our collector ran for four weekday mornings, too few to learn from.

The generator's settings are in `SETTINGS` at the top of `planner/generator.py`. Bus lateness is set so about 76% of buses run on time, in line with OC Transpo's published 74 to 77%. The other settings, such as how often the O-Train is disrupted and how often an alert is posted, are labelled as assumptions. We fixed them before comparing planners, and experiment E4 sweeps the disruption rate instead of picking one value. Synthetic mornings also tell us the true outcome of every pick, which is what the experiments score.

The collector (`collector/collector.py`, `template.yaml`, `deploy.sh`) is a scheduled AWS Lambda function that saved OC Transpo's GTFS-Realtime trip updates to S3 every two minutes on weekday mornings. `tools/to_csv.py` turns one saved snapshot into a CSV.

## Setup

```bash
git clone https://github.com/CynicalD/TransitRoutePlanner_3106.git
cd TransitRoutePlanner_3106
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

The planner and the tests use only the Python standard library (we used Python 3.14). `matplotlib` draws the experiment figures. `gtfs-realtime-bindings` and `python-dotenv` are only needed for the collector and `tools/`. On Windows, use `.venv\Scripts\python` in place of `.venv/bin/python`.

## Usage

```bash
.venv/bin/python plan.py "SOUTH KEYS" 08:00 08:35                      # normal morning
.venv/bin/python plan.py "SOUTH KEYS" 08:00 08:35 --alert              # O-Train alert posted
.venv/bin/python plan.py "PARLIAMENT ~ PARLEMENT" 08:00 08:35 --alert  # downtown
.venv/bin/python plan.py 6018 07:30 08:35 --alert                      # stop ID: Hunt Club / Hawthorne
.venv/bin/python plan.py "SOUTH KEYS" 08:00 08:35 --alert --history 10 # learn from only 10 mornings
```

| Argument | Meaning |
|---|---|
| `origin` | a station name from the timetable (`"SOUTH KEYS"`, any case) or a stop ID |
| `leave_after` | earliest departure, `HH:MM` |
| `deadline` | when class starts, `HH:MM` |
| `--alert` | an O-Train delay alert is posted this morning |
| `--history N` | how many synthetic past mornings to learn from (default 200) |

The destination is always Carleton. The output lists each candidate route with its chance of arriving on time, then what each planner picks.

## Experiments

```bash
.venv/bin/python -m experiments.run
```

This takes about a second, uses fixed random seeds, and writes tables (CSV) and figures (PNG) to `experiments/results/`. Each planner learns from 200 synthetic past mornings (seed 1) and is tested on 2,000 different mornings (seed 2). On each test morning a planner sees only whether an alert was posted and picks a route. We then ride that route through the morning's true delays and record whether it arrived on time. There are four trips: South Keys for 8:35, 10:05 and 11:35 classes, and Parliament for an 8:35 class.

| | Question | Result |
|---|---|---|
| E1 | How often does each planner arrive on time? | Ours 91.9%, both baselines 89.7%. On alert mornings, 63.2% against 46.1% |
| E2 | Are the predicted probabilities honest? | Brier score 0.063. When we predict 96%, 96.7% arrive on time. On alert mornings we're slightly pessimistic: we predict 56% and 62.4% arrive |
| E3 | How much history does the model need? | Behind the schedule planner with 10 past mornings, level at 25, ahead from 50 |
| E4 | When does it help? | The gain over the schedule planner grows with how often the O-Train is disrupted: 0.0 points at 2% of mornings, 2.1 at 10%, 5.2 at 20% |

All of these use synthetic delays. See the limitations below.

## Tests

```bash
.venv/bin/python -m unittest -v
```

There are 11 tests. `test_search` checks A\* on a small hand-made network and on three real trips. `test_model` reproduces every number in two hand-worked examples of the Bayes calculation. `test_baselines` checks both baseline planners, including a missed transfer.

## Repository layout

```
plan.py                  command-line planner
planner/
  gtfs_static.py         builds the timetable extract from OC Transpo's GTFS zip, and loads it
  search.py              timetable index, heuristic, A* search
  generator.py           synthetic mornings and their settings
  delay_model.py         prior, alert likelihood, posterior
  simulate.py            rides a route through a morning; P(on time)
  baselines.py           schedule and average-delay planners
experiments/run.py       experiments E1 to E4
experiments/results/     their tables and figures
tests/                   unit tests
data/static/             timetable extract (real data)
collector/               GTFS-Realtime collector (AWS Lambda); deployed with template.yaml and deploy.sh
tools/to_csv.py          converts one collected snapshot to a CSV
```

## Limitations

- The results come from synthetic delays on a real timetable. Real delays are messier, so real gains would likely be smaller.
- The only evidence is one yes/no O-Train alert, and there are only two kinds of morning. Each route runs the same delay all morning, and buses are never early.
- The prior isn't smoothed. If the history contains no disrupted mornings, the model can't represent one, so with very little history (`--history 10`) an alert changes nothing.
- Six routes, one destination, weekday mornings.

## Team

Rayan Hassan and Vedant Dhawal.

## Licence

Code: MIT (see `LICENSE`). Timetable data from OC Transpo's GTFS feed. Contains information licensed under the Open Government Licence – City of Ottawa.
