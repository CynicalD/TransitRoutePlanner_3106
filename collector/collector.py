"""Polls OC Transpo's GTFS-RT feeds and archives each raw snapshot, to local disk or S3."""
import gzip
import os
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

FEEDS = {
    "tu": "https://nextrip-public-api.azure-api.net/octranspo/gtfs-rt-tp/beta/v1/TripUpdates",
    "vp": "https://nextrip-public-api.azure-api.net/octranspo/gtfs-rt-vp/beta/v1/VehiclePositions",
}

try:
    OTTAWA = ZoneInfo("America/Toronto")
except ZoneInfoNotFoundError:
    # Some Lambda images ship without tz data. Fixed EST is fine: the project ends before DST starts.
    OTTAWA = timezone(timedelta(hours=-5))


def fetch(url, key):
    req = urllib.request.Request(url, headers={"Ocp-Apim-Subscription-Key": key})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read()


def snapshot_path(feed, now):
    return f"raw/{now:%Y-%m-%d}/{feed}/{now:%H%M%S}.pb.gz"


def poll_once(key, save):
    """Fetch every feed once and save each response. Returns the paths saved."""
    now = datetime.now(OTTAWA)
    saved = []
    for feed, url in FEEDS.items():
        try:
            blob = gzip.compress(fetch(url, key))
        except Exception as e:  # one failed feed shouldn't lose the other
            print(f"{now:%H:%M:%S} {feed} failed: {e}")
            continue
        path = snapshot_path(feed, now)
        save(path, blob)
        saved.append(path)
    return saved


def local_saver(root):
    def save(path, blob):
        full = os.path.join(root, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(blob)
    return save


def s3_saver(bucket):
    import boto3  # bundled in the Lambda runtime
    s3 = boto3.client("s3")
    return lambda path, blob: s3.put_object(Bucket=bucket, Key=path, Body=blob)


def lambda_handler(event, context):
    saved = poll_once(os.environ["OCPRIMARYKEY"], s3_saver(os.environ["BUCKET"]))
    if not saved:
        raise RuntimeError("no feed saved")  # shows up as a Lambda error in CloudWatch
    return {"saved": saved}


if __name__ == "__main__":
    import argparse
    from dotenv import load_dotenv

    parser = argparse.ArgumentParser(description="Run the collector locally.")
    parser.add_argument("--out", default="data", help="folder to write raw/ into")
    parser.add_argument("--every", type=int, default=60, help="seconds between polls")
    parser.add_argument("--once", action="store_true", help="poll once and exit")
    args = parser.parse_args()

    load_dotenv()
    key = os.environ["OCPRIMARYKEY"]
    save = local_saver(args.out)
    while True:
        start = time.time()
        print(poll_once(key, save))
        if args.once:
            break
        time.sleep(max(0, args.every - (time.time() - start)))
