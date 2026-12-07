"""Flujos históricos y escenarios emparejados de media hora."""
import csv
import gzip
import json
import math
from collections import defaultdict
from datetime import datetime, timedelta
from statistics import mean, median
from prepare import DATA, START, SPLIT, END, km


class History:
    def __init__(self):
        self.stations = json.loads((DATA / "stations.json").read_text())
        self.index = {s["id"]: i for i, s in enumerate(self.stations)}
        self.caps = [s["cap"] for s in self.stations]
        self.days = defaultdict(lambda: defaultdict(list))
        self.trip_ids = defaultdict(list)
        with gzip.open(DATA / "events.csv.gz", "rt") as file:
            for row in csv.DictReader(file):
                t = datetime.fromisoformat(row["time"])
                self.trip_ids[t].append(int(row["trip"]))
                self.days[t.date()][t.hour * 60 + t.minute].append(
                    (self.index[int(row["station"])], int(row["effect"])))
        self.train = []
        day = datetime.fromisoformat(START).date()
        while day.isoformat() < SPLIT:
            self.train.append(day)
            day += timedelta(days=1)

    def path(self, t):
        points = []
        for m in range(1, 31):
            instant = t + timedelta(minutes=m)
            points.append(self.days[instant.date()][instant.hour * 60 + instant.minute])
        return points

    def scenarios(self, t):
        # Un mismo día y franja para todas las estaciones conserva sus dependencias.
        return [self.path(datetime.combine(d, t.time())) for d in self.train
                if (d.weekday() < 5) == (t.weekday() < 5)
                and (datetime.combine(d, t.time()) + timedelta(minutes=30)).isoformat()[:10] < SPLIT]

    def delay(self, a, b):
        # Recorrido urbano aproximado, 12 km/h y dos minutos de manipulación.
        return 2 + math.ceil(km(self.stations[a], self.stations[b]) * 5)


def counts(path, n):
    result = [[0, 0] for _ in range(n)]
    for minute in path:
        for i, delta in minute:
            result[i][int(delta > 0)] += 1
    return result


def tick(stock, caps, events, on_change=None):
    for i, delta in events:
        previous = stock[i]
        stock[i] = min(caps[i], max(0, previous + delta))
        if on_change and stock[i] != previous:
            on_change(i, delta)


def simulate(stock, caps, path, move=None):
    stock = stock.copy()
    cargo = 0
    if move:
        a, b, amount, eta = move
        if a == b or not 1 <= amount <= stock[a] or amount > caps[b] - stock[b] or eta < 1:
            raise ValueError("Traslado incompatible con el inventario.")
        stock[a] -= amount
        cargo = amount
    burden = [0] * len(stock)
    for minute, events in enumerate(path, 1):
        tick(stock, caps, events)
        if move and minute >= eta:
            unload = min(cargo, caps[b] - stock[b])
            cargo -= unload
            stock[b] += unload
        for i, value in enumerate(stock):
            burden[i] += value in (0, caps[i])
    return stock, burden, cargo


def compare(history, t, stock, caps, a, b, amount, remaining=30):
    eta = history.delay(a, b)
    pairs = []
    effects = []
    for path in history.scenarios(t):
        path=path[:remaining]
        before = simulate(stock, caps, path)[1]
        after = simulate(stock, caps, path, (a, b, amount, eta))[1]
        pairs.append((sum(before), sum(after)))
        effects.append([x-y for x, y in zip(before, after)])
    gains = sorted(x-y for x,y in pairs)
    return dict(before=round(mean(x for x,y in pairs), 2), after=round(mean(y for x,y in pairs), 2),
                gain=round(mean(gains), 2), worse=round(sum(x<0 for x in gains)/len(gains),3),
                interval=[gains[int((len(gains)-1)*q)] for q in (.1,.9)], n=len(gains), delay=eta,
                stations=[round(mean(col),2) for col in zip(*effects)])
