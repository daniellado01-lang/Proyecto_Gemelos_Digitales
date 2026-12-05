"""Desglosa el error a 30 minutos y reproduce las dos decisiones de la defensa."""
import json
import random
from collections import defaultdict
from datetime import datetime, timedelta
from statistics import mean
from asset import Asset
from model import History, counts, compare, simulate
from occupation import observations
from prepare import DATA, SPLIT


def evidence():
    h=History()
    obs=observations()
    by_station=defaultdict(list)
    by_day=defaultdict(list)
    replay=[]
    profiles={}
    for clock,rows in obs.items():
        if clock[:10]<SPLIT:
            continue
        t=datetime.fromisoformat(clock)
        target=obs.get((t+timedelta(minutes=30)).isoformat(timespec="minutes"))
        if not target or len(rows)!=10 or len(target)!=10:
            continue
        group=(t.weekday()<5,t.time())
        if group not in profiles:
            samples=[counts(p,10) for p in h.scenarios(t)]
            profiles[group]=[mean(x[i][1]-x[i][0] for x in samples) for i in range(10)]
        stock=[rows[s["id"]][0] for s in h.stations]
        caps=[sum(rows[s["id"]]) for s in h.stations]
        rebuilt=simulate(stock,caps,h.path(t))[0]
        for i,s in enumerate(h.stations):
            truth=target[s["id"]][0]
            pred=min(caps[i],max(0,stock[i]+profiles[group][i]))
            e=abs(pred-truth)
            persistence=abs(stock[i]-truth)
            by_station[s["id"]].append(e)
            by_day[t.date()].append(persistence-e)
            replay.append(abs(rebuilt[i]-truth))
    rng=random.Random(42)
    days=list(by_day)
    deltas=[]
    for _ in range(1000):
        group=rng.choices(days,k=len(days))
        deltas.append(sum(sum(by_day[d]) for d in group)/sum(len(by_day[d]) for d in group))
    deltas.sort()
    report={"stock_mae_por_estacion":{k:round(mean(v),4) for k,v in by_station.items()},
            "mejora_sobre_persistencia_IC95_bootstrap_dias":[round(deltas[i],4) for i in (24,974)],
            "MAE_reconstruccion_con_viajes_conocidos":round(mean(replay),4),"episodios":[]}
    for a,b in [(0,1),(4,0)]:
        asset=Asset(h)
        estimate=compare(h,asset.clock,asset.stock,asset.caps,a,b,3)
        asset.move(dict(a=a,b=b,qty=3,key="defensa",version=asset.sample()["version"]))
        for _ in range(30): asset.step()
        report["episodios"].append(dict(origen=h.stations[a]["name"],destino=h.stations[b]["name"],
                                        estimacion=estimate,sin=asset.ref_score,con=asset.score))
    (DATA/"evidence.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    evidence()
