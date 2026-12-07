"""Descarga el extracto OSM del Ferry Building y prepara las rutas de la demo."""
import heapq
import json
import math
import sys
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

WEST, SOUTH, EAST, NORTH = -122.4021, 37.7878, -122.3878, 37.8019
SCALE = 52000
X_SCALE = SCALE * math.cos(math.radians(37.795))
ROAD = {"primary","secondary","tertiary","residential","unclassified","living_street","service",
        "primary_link","secondary_link","tertiary_link","trunk","trunk_link"}


def project(lon, lat):
    return [round((float(lon)-WEST)*X_SCALE,1),round((NORTH-float(lat))*SCALE,1)]


def shortest(graph, start, end):
    queue=[(0,start)]
    distance={start:0}
    parent={}
    while queue:
        cost, node=heapq.heappop(queue)
        if node==end:
            path=[end]
            while path[-1]!=start:
                path.append(parent[path[-1]])
            return path[::-1]
        if cost>distance[node]:
            continue
        for nxt,weight in graph[node]:
            new=cost+weight
            if new<distance.get(nxt,math.inf):
                distance[nxt]=new
                parent[nxt]=node
                heapq.heappush(queue,(new,nxt))
    raise ValueError("No hay ruta entre las estaciones seleccionadas")


def build(root):
    nodes={n.get("id"):project(n.get("lon"),n.get("lat")) for n in root.findall("node")}
    layers=defaultdict(list)
    graph=defaultdict(list)
    cycle_graph=defaultdict(list)
    snap=set()
    labels={}
    for way in root.findall("way"):
        tags={t.get("k"):t.get("v") for t in way.findall("tag")}
        refs=[n.get("ref") for n in way.findall("nd")]
        pts=[nodes[k] for k in refs if k in nodes]
        if len(pts)<2 or len(pts)!=len(refs): continue
        road=tags.get("highway")
        bicycle=tags.get("bicycle")
        allowed = road in (ROAD-{"trunk","trunk_link"}) or road=="cycleway" or (
            road in ("path","pedestrian","footway") and bicycle in ("yes","designated"))
        if allowed and bicycle not in ("no","private","dismount") and (
                tags.get("access") not in ("no","private") or bicycle in ("yes","designated")):
            direction=tags.get("oneway:bicycle",tags.get("oneway","yes" if tags.get("junction")=="roundabout" else "no"))
            if "oneway:bicycle" not in tags and any(
                    v.startswith("opposite") for k,v in tags.items() if k.startswith("cycleway")):
                direction="no"
            for a,b in zip(refs,refs[1:]):
                cost=math.dist(nodes[a],nodes[b])*(.8 if road=="cycleway" else 1)
                if direction!="-1": cycle_graph[a].append((b,cost))
                if direction not in ("yes","1","true"): cycle_graph[b].append((a,cost))
        if road in ROAD:
            layers["roads"].append(pts)
            if tags.get("access") not in ("no","private") and tags.get("motor_vehicle")!="no":
                direction=tags.get("oneway","yes" if tags.get("junction")=="roundabout" else "no")
                for a,b in zip(refs,refs[1:]):
                    length=math.dist(nodes[a],nodes[b])
                    if direction!="-1": graph[a].append((b,length))
                    if direction not in ("yes","true","1"): graph[b].append((a,length))
                if road!="service": snap.update(refs)
            name=tags.get("name","")
            if name in ("Market Street","The Embarcadero","Broadway","Battery Street","Folsom Street","Howard Street"):
                a,b=pts[0],pts[-1]
                x,y=(a[0]+b[0])/2,(a[1]+b[1])/2
                length=math.dist(a,b)
                if 70<x<510 and 40<y<680 and length>labels.get(name,[0])[0]:
                    angle=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
                    labels[name]=[length,x,y,(angle+90)%180-90]
        elif tags.get("natural")=="coastline": layers["coast"].append(pts)
        elif tags.get("man_made")=="pier": layers["piers"].append(pts)
        elif "building" in tags: layers["blocks"].append(pts)
        elif tags.get("leisure") in ("park","garden") or tags.get("landuse")=="grass": layers["green"].append(pts)
    stations=json.loads(Path("data/stations.json").read_text())
    points=[project(s["lon"],s["lat"]) for s in stations]
    nearest=[min(snap,key=lambda n:math.dist(p,nodes[n])) for p in points]
    routes={}
    for i,start in enumerate(nearest):
        for j,end in enumerate(nearest):
            if i!=j:
                routes[f"{i}-{j}"]=[points[i]]+[nodes[n] for n in shortest(graph,start,end)]+[points[j]]
    assert layers["roads"] and layers["coast"] and len(routes)==90
    cycle_nodes=[min(cycle_graph,key=lambda n:math.dist(point,nodes[n])) for point in points]
    bike_routes={}
    for i,start in enumerate(cycle_nodes):
        for j,end in enumerate(cycle_nodes):
            if i!=j:
                bike_routes[f"{i}-{j}"]=[points[i]]+[nodes[n] for n in shortest(cycle_graph,start,end)]+[points[j]]
    # Extiende la geometría hasta el borde visible para las recogidas que salen de la zona.
    external={}
    index={s["id"]:i for i,s in enumerate(stations)}
    for ride in json.loads(Path("data/episode_rides.json").read_text()):
        if ride["destination"] in index:
            continue
        a=index[ride["origin"]]
        key=f"{a}-{ride['destination']}"
        if key in external:
            continue
        target=project(*ride["endpoint"])
        candidates=sorted(cycle_graph,key=lambda n:math.dist(nodes[n],target))
        for end in candidates:
            try:
                near=[nodes[n] for n in shortest(cycle_graph,cycle_nodes[a],end)]
            except ValueError:
                continue
            external[key]=[points[a],*near,target]
            break
        if key not in external:
            raise ValueError(f"Sin tramo ciclista para {key}")
    return dict(width=round((EAST-WEST)*X_SCALE),height=round((NORTH-SOUTH)*SCALE),external=external,
                points=points,routes=routes,bike_routes=bike_routes,layers=layers,labels={k:v[1:] for k,v in labels.items()},
                source="© OpenStreetMap contributors · ODbL 1.0")


if __name__=="__main__":
    url=f"https://api.openstreetmap.org/api/0.6/map?bbox={WEST},{SOUTH},{EAST},{NORTH}"
    if len(sys.argv)>1:
        root=ET.parse(sys.argv[1]).getroot()
    else:
        req=urllib.request.Request(url,headers={"User-Agent":"UIE-FerryBuilding-StudentProject/1.0"})
        with urllib.request.urlopen(req,timeout=90) as resp: root=ET.parse(resp).getroot()
    Path("web/ferry-map.json").write_text(json.dumps(build(root),separators=(",",":")),encoding="utf8")
