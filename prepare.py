"""Prepara ocho semanas de Bay Area Bike Share con la biblioteca estándar."""
import csv
import gzip
import hashlib
import json
import lzma
import math
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
RAW = ROOT / "raw"
START, SPLIT, END = "2016-01-04", "2016-02-15", "2016-02-29"
BLOBS = {"station": "e758b620fccf8ebb819f70344c590cdfdbfe408d",
         "trip": "6f27cdaedb2e51061d3287683aa0327183b833ed",
         "status": "eed87bfde44f9ff2d59c84e8668c63bb2803ab65"}


def source(kind):
    RAW.mkdir(exist_ok=True)
    file = RAW / (kind + ".xz")
    if not file.exists():
        url = f"https://raw.githubusercontent.com/TwinkleBill/babs_open_data_year_3/master/201608_{kind}_data.csv.xz"
        tmp = file.with_suffix(".tmp")
        urllib.request.urlretrieve(url, tmp)
        tmp.replace(file)
    content = file.read_bytes()
    if hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest() != BLOBS[kind]:
        raise ValueError(f"El archivo {file} no coincide con la fuente.")
    return lzma.open(file, "rt", encoding="utf-8-sig", newline="")


def km(a, b):
    lat = math.radians((a["lat"] + b["lat"]) / 2)
    return 111.2 * math.hypot(a["lat"] - b["lat"], (a["lon"] - b["lon"]) * math.cos(lat))


def prepare():
    DATA.mkdir(exist_ok=True)
    with source("station") as file:
        stations = [dict(id=int(r["station_id"]), name=r["name"], cap=int(r["dockcount"]),
                         lat=float(r["lat"]), lon=float(r["long"])) for r in csv.DictReader(file)
                    if r["landmark"] == "San Francisco" and installed(r["installation"])]
    anchor = next(s for s in stations if s["id"] == 50)
    zone = sorted(stations, key=lambda s: km(anchor, s))[:10]
    (DATA / "stations.json").write_text(json.dumps(zone, indent=2), encoding="utf8")
    ids = {s["id"] for s in zone}
    with source("station") as file:
        coords={int(r["station_id"]):[float(r["long"]),float(r["lat"])] for r in csv.DictReader(file)}
    events = []
    rides = []
    with source("trip") as file:
        for r in csv.DictReader(file):
            if r["Start Date"].startswith("2/17/2016 ") and int(r["Start Terminal"]) in ids:
                departure=datetime.strptime(r["Start Date"],"%m/%d/%Y %H:%M")
                arrival=datetime.strptime(r["End Date"],"%m/%d/%Y %H:%M")
                begin=datetime(2016,2,17,18)
                if begin < departure <= datetime(2016,2,17,18,30) and departure<arrival:
                    rides.append(dict(trip=int(r["Trip ID"]),bike=int(r["Bike #"]),
                                      origin=int(r["Start Terminal"]),destination=int(r["End Terminal"]),
                                        endpoint=coords[int(r["End Terminal"])],
                                      start=int((departure-begin).total_seconds()//60),
                                      end=int((arrival-begin).total_seconds()//60)))
            for prefix, effect in [("Start", -1), ("End", 1)]:
                sid = int(r[prefix + " Terminal"])
                if sid not in ids:
                    continue
                t = datetime.strptime(r[prefix + " Date"], "%m/%d/%Y %H:%M")
                if START <= t.date().isoformat() < END:
                    events.append((t.isoformat(timespec="minutes"), sid, effect, int(r["Trip ID"])))
    with gzip.open(DATA / "events.csv.gz", "wt", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["time", "station", "effect", "trip"])
        writer.writerows(sorted(events))
    print(len(events), "salidas y llegadas registradas")
    (DATA/"episode_rides.json").write_text(json.dumps(rides,indent=2),encoding="utf8")


def installed(value):
    for fmt in ("%m/%d/%Y", "%m/%d/%y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat() <= START
        except ValueError:
            continue
    return False  # Fecha ambigua en el inventario de origen.


if __name__ == "__main__":
    prepare()
