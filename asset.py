"""Activo simulado, reloj, telemetría y ejecución de la orden de traslado."""
import uuid
import json
from prepare import DATA
from time import monotonic
from datetime import datetime, timedelta, timezone
from model import tick
from occupation import observations


class Asset:
    def __init__(self, history):
        self.h = history
        self.obs = observations()
        self.rides={r["trip"]:r for r in json.loads((DATA/"episode_rides.json").read_text())}
        self.reset()

    def reset(self):
        self.begin = datetime(2016,2,17,18,0)
        rows=self.obs.get(self.begin.isoformat(timespec="minutes"),{})
        if len(rows)==len(self.h.stations):
            self.stock=[rows[s["id"]][0] for s in self.h.stations]
            self.caps=[sum(rows[s["id"]]) for s in self.h.stations]
            self.origin="Ocupación medida al inicio"
        else:
            self.caps=self.h.caps.copy()
            self.stock=[max(1,c//2) for c in self.caps]
            self.stock[self.h.index[50]]=1
            self.origin="Inventario inicial de ensayo; viajes históricos"
        self.ref=self.stock.copy()
        self.score=self.ref_score=self.minute=self.cargo=0
        self.running=False
        self.elapsed=0.0
        self.resumed=monotonic()
        self.order=None
        self.activity=[]
        self.cycling={}
        self.path=self.h.path(self.begin)
        self.run_id=uuid.uuid4().hex
        self.clock=self.begin
        self.revision=0

    def step(self):
        if self.minute>=30:
            self.running=False
            return
        events=self.path[self.minute]
        self.minute+=1
        self.clock+=timedelta(minutes=1)
        for trip in list(self.cycling):
            ride=self.cycling[trip]
            if ride["destination"] not in self.h.index and ride["end"]<=self.minute:
                del self.cycling[trip]
        ids=self.h.trip_ids.get(self.clock,[])
        for idx,event in enumerate(events):
            station,delta=event
            trip=ids[idx] if idx<len(ids) else None
            before=self.stock[station]
            tick(self.stock,self.caps,[event])
            changed=self.stock[station]!=before
            ride=self.rides.get(trip)
            if ride and delta<0 and changed:
                self.cycling[trip]=ride
            if delta>0:
                ride=self.cycling.pop(trip,None)
            if changed:
                self.record_ride(station,delta)
                if ride:
                    self.activity[-1]["bike"]=ride["bike"]
        tick(self.ref,self.caps,events)
        if self.order and self.minute>=self.order["arrival"]:
            b=self.order["b"]
            unload=min(self.cargo,self.caps[b]-self.stock[b])
            self.stock[b]+=unload
            self.cargo-=unload
            if unload:
                self.record("unload",b,unload)
        self.score+=sum(v in (0,c) for v,c in zip(self.stock,self.caps))
        self.ref_score+=sum(v in (0,c) for v,c in zip(self.ref,self.caps))
        self.running=self.running and self.minute<30
        self.revision+=1
        self.elapsed=0.0
        self.resumed=monotonic()

    def phase(self):
        seconds=self.elapsed + (monotonic()-self.resumed if self.running else 0)
        return min(1.0, seconds/2)

    def play(self):
        if not self.running and self.minute<30:
            self.resumed=monotonic()
            self.running=True

    def pause(self):
        self.elapsed=2*self.phase()
        self.running=False

    def move(self, body):
        if self.order and self.order["key"]==body["key"]:
            return
        if body["version"] != [self.run_id,self.revision] or self.order or self.minute>=30:
            raise ValueError("El estado ha cambiado. Pausa y vuelve a comparar.")
        a,b,qty=[body[k] for k in ("a","b","qty")]
        if not all(type(x) is int for x in (a,b,qty)) or not (0<=a<len(self.stock) and 0<=b<len(self.stock)):
            raise ValueError("Estación o cantidad no válida.")
        eta=self.h.delay(a,b)
        if a==b or not 1<=qty<=min(6,self.stock[a],self.caps[b]-self.stock[b]) or eta+self.minute>30:
            raise ValueError("El traslado supera el tiempo, las plazas o las bicicletas disponibles.")
        self.order=dict(a=a,b=b,departure=self.minute,arrival=self.minute+eta,key=body["key"])
        self.stock[a]-=qty
        self.cargo=qty
        self.record("load",a,qty)
        self.revision+=1

    def record(self, kind, station, quantity):
        self.activity.append(dict(kind=kind, station=station, quantity=quantity,
                                  time=self.clock.strftime("%H:%M")))

    def record_ride(self, station, delta):
        self.record("return" if delta>0 else "pickup",station,1)

    def sample(self):
        return dict(version=[self.run_id,self.revision],time=self.clock.isoformat()+"-08:00",
                    sent=datetime.now(timezone.utc).isoformat(), stock=self.stock.copy(), caps=self.caps.copy(),
                    ref=self.ref.copy(),score=self.score,ref_score=self.ref_score,minute=self.minute,
                    running=self.running,order=self.order,cargo=self.cargo,origin=self.origin,
                    activity=self.activity.copy(),phase=self.phase(),cycling=list(self.cycling.values()))
