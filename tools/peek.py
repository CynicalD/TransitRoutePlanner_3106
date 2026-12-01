#Prints a quick summary of one archived trip-updates snapshot, to check the collector works.
import collections
import gzip
import sys
from datetime import datetime

from google.transit import gtfs_realtime_pb2 as rt

ROUTES = ["98", "48", "10", "111", "6", "105"]

msg = rt.FeedMessage()
msg.ParseFromString(gzip.open(sys.argv[1]).read())
print("feed time:", datetime.fromtimestamp(msg.header.timestamp), "| trips:", len(msg.entity))

trips = collections.Counter()
canceled = collections.Counter()
for e in msg.entity:
    trip = e.trip_update.trip
    trips[trip.route_id] += 1
    if trip.schedule_relationship == rt.TripDescriptor.CANCELED:
        canceled[trip.route_id] += 1

for r in ROUTES:
    print(f"route {r:>4}: {trips[r]:2} trips, {canceled[r]} canceled")
