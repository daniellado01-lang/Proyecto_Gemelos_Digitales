"""Extrae las lecturas a la hora y a la media hora y comprueba el stock."""
import bisect
import csv
import gzip
import json
from collections import defaultdict
from datetime import datetime, timedelta
from statistics import mean
from model import History, counts
from prepare import DATA, END, START, SPLIT, source


def extract():
    h = History()
    records = {}
    with source("status") as stream:
        reader = csv.reader(stream)
        header = [x.strip().lower().replace(" ", "_") for x in next(reader)]
        station, bikes, docks, time = [header.index(x) for x in ("station_id","bikes_available","docks_available","time")]
        selected = {str(s["id"]) for s in h.stations}
        for row in reader:
            if row[station] not in selected:
                continue
            raw = row[time].strip()
            date, hour = raw.split(" ", 1)
            if int(hour.split(":")[1]) not in (0,30):
                continue
            date = date.replace("/","-")
            parts = list(map(int,date.split("-")))
            year, month, day = parts if parts[0]>1000 else (parts[2],parts[0],parts[1])
            if (year,month) not in ((2016,1),(2016,2)):
                continue
            clock = datetime(year,month,day,*map(int,hour.split(":")[:2])).isoformat(timespec="minutes")
            if not START <= clock[:10] < END:
                continue
            n, free = int(row[bikes]),int(row[docks])
            if min(n,free)>=0 and n+free>0:
                records[clock,int(row[station])] = (n, free)
    with gzip.open(DATA/"occupation.csv.gz","wt",newline="") as out:
        writer=csv.writer(out)
        writer.writerow(["time","id","bikes","docks"])
        for (clock,sid),(n,free) in sorted(records.items()):
            writer.writerow([clock,sid,n,free])


def observations():
    result = defaultdict(dict)
    path=DATA/"occupation.csv.gz"
    if path.exists():
        with gzip.open(path,"rt") as file:
            for r in csv.DictReader(file):
                result[r["time"]][int(r["id"])]=(int(r["bikes"]),int(r["docks"]))
    return result


def validate_stock():
    h, obs = History(), observations()
    errors = defaultdict(list)
    typical = defaultdict(list)
    for clock, rows in obs.items():
        t=datetime.fromisoformat(clock)
        if clock[:10]<SPLIT:
            for sid,(n,_) in rows.items():
                typical[sid,t.weekday()<5,t.time()].append(n)
    cache={}
    for clock, rows in obs.items():
        if clock[:10]<SPLIT:
            continue
        t=datetime.fromisoformat(clock)
        end=t+timedelta(minutes=30)
        future=obs.get(end.isoformat(timespec="minutes"),{})
        key=t.weekday()<5,t.time()
        if key not in cache:
            examples=[counts(p,len(h.caps)) for p in h.scenarios(t)]
            cache[key]=[mean(x[i][1]-x[i][0] for x in examples) for i in range(len(h.caps))]
        for sid,(n,free) in rows.items():
            ref=typical.get((sid,end.weekday()<5,end.time()))
            if sid not in future or not ref:
                continue
            target=future[sid][0]
            prediction=min(n+free,max(0,n+cache[key][h.index[sid]]))
            for name,val in (("modelo",prediction),("persistencia",n),("franja",mean(ref))):
                errors[name].append(abs(val-target))
    if not errors:
        raise ValueError("No hay pares de observaciones para validar.")
    report=dict(pares=len(errors["modelo"]),MAE={k:round(mean(v),4) for k,v in errors.items()},
                lecturas=sum(map(len,obs.values())), disponibles_por_estacion={
                    s["id"]:sum(s["id"] in r for r in obs.values()) for s in h.stations})
    (DATA/"stock_validation.json").write_text(json.dumps(report,indent=2))
    print(report)


if __name__=="__main__":
    extract()
    validate_stock()
