#Checks our routes only, we don't need the whole city, and also for regular mornings and times. Trips that start between 6 am to 12pm
#Also make platforms (like south keys A/B into one, cuz it's simpler) To add more routes, add route id
import csv
import io
import zipfile

ROUTES = {"1-373": "Line 1", "2-354": "Line 2", "98": "98", "48": "48", "10": "10", "111": "111"}
EXTRACT_COLUMNS = ["trip_id", "route", "headsign", "stop_sequence", "stop_id", "station_id",
                   "station_name", "arrival", "departure"]


def to_minutes(hhmmss):
    """'09:48:00' -> 588.0 minutes after midnight. GTFS allows hours past 24."""
    h, m, s = (int(x) for x in hhmmss.split(":"))
    return h * 60 + m + s / 60


def _rows(zf, name):
    with zf.open(name) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))


def _active_services(zf, date):
    #Service IDs running on date ('YYYYMMDD'), from calendar.txt plus its exceptions.
    weekday = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    import datetime
    day = weekday[datetime.datetime.strptime(date, "%Y%m%d").weekday()]
    services = {c["service_id"] for c in _rows(zf, "calendar.txt")
                if c[day] == "1" and c["start_date"] <= date <= c["end_date"]}
    for c in _rows(zf, "calendar_dates.txt"):
        if c["date"] == date:
            (services.add if c["exception_type"] == "1" else services.discard)(c["service_id"])
    return services


def build_extract(zip_path, out_csv, date, start="06:00:00", end="12:00:00"):
    #Write every stop time of our routes' trips that start between start and end on date.
    with zipfile.ZipFile(zip_path) as zf:
        services = _active_services(zf, date)
        trips = {t["trip_id"]: t for t in _rows(zf, "trips.txt")
                 if t["route_id"] in ROUTES and t["service_id"] in services}
        stops = {s["stop_id"]: s for s in _rows(zf, "stops.txt")}

        by_trip = {}
        for st in _rows(zf, "stop_times.txt"):
            if st["trip_id"] in trips:
                by_trip.setdefault(st["trip_id"], []).append(st)

    rows = []
    for trip_id, sts in by_trip.items():
        sts.sort(key=lambda st: int(st["stop_sequence"]))
        if not start <= sts[0]["departure_time"] <= end:
            continue
        trip = trips[trip_id]
        for st in sts:
            stop = stops[st["stop_id"]]
            station_id = stop["parent_station"] or stop["stop_id"]
            rows.append({
                "trip_id": trip_id,
                "route": ROUTES[trip["route_id"]],
                "headsign": trip["trip_headsign"],
                "stop_sequence": st["stop_sequence"],
                "stop_id": st["stop_id"],
                "station_id": station_id,
                "station_name": stops[station_id]["stop_name"],
                "arrival": st["arrival_time"],
                "departure": st["departure_time"],
            })

    with open(out_csv, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=EXTRACT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def load_extract(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Build data/static/timetable.csv from the GTFS zip.")
    parser.add_argument("zip_path", help="GTFSExport.zip from OC Transpo")
    parser.add_argument("--date", default="20261203", help="a normal weekday, YYYYMMDD")
    parser.add_argument("--out", default="data/static/timetable.csv")
    args = parser.parse_args()
    print(build_extract(args.zip_path, args.out, args.date), "rows written to", args.out)
