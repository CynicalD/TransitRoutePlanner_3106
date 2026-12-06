#turns one archived trip-updates snapshot (binary protobuf) into a readable CSV so i can see dis
import csv
import gzip
import sys
from datetime import datetime

from google.transit import gtfs_realtime_pb2 as rt


def hhmmss(epoch):
    return datetime.fromtimestamp(epoch).strftime("%H:%M:%S") if epoch else ""


snapshot, out_path = sys.argv[1], sys.argv[2]
msg = rt.FeedMessage()
msg.ParseFromString(gzip.open(snapshot).read())

with open(out_path, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["feed_time", "trip_id", "route", "trip_status", "stop_sequence", "stop_id", "predicted_arrival"])
    for e in msg.entity:
        trip = e.trip_update.trip
        status = rt.TripDescriptor.ScheduleRelationship.Name(trip.schedule_relationship)
        for s in e.trip_update.stop_time_update or [None]:
            writer.writerow([hhmmss(msg.header.timestamp), trip.trip_id, trip.route_id, status,
                             s.stop_sequence if s else "", s.stop_id if s else "",
                             hhmmss(s.arrival.time or s.departure.time) if s else ""])
print("wrote", out_path)
