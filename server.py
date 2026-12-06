"""Arranque local y servicios HTTP del activo y del gemelo."""
import argparse
import json
import os
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from contextlib import closing
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from asset import Asset
from model import History, compare
from prepare import DATA, ROOT

H=None
LOCK=threading.RLock()
LAST={}
STOP=threading.Event()
ASSET=os.getenv("ASSET_URL","http://127.0.0.1:8766")
DB=ROOT/"runtime"/"telemetry.db"


def request_asset(path, body=None):
    raw=None if body is None else json.dumps(body).encode()
    req=urllib.request.Request(ASSET+path,data=raw,headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=2) as res:
            return json.load(res)
    except urllib.error.HTTPError as e:
        raise ValueError(json.load(e).get("error","Orden rechazada")) from e


def poll():
    DB.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(DB)) as db:
        db.execute("CREATE TABLE IF NOT EXISTS frames(id INTEGER PRIMARY KEY, received TEXT, payload TEXT)")
        while not STOP.is_set():
            try:
                frame=request_asset("/sample")
                now=datetime.now(timezone.utc).isoformat()
                db.execute("INSERT INTO frames(received,payload) VALUES(?,?)",(now,json.dumps(frame)))
                db.commit()
                valid=len(frame["stock"])==len(H.caps) and all(0<=v<=c for v,c in zip(frame["stock"],frame["caps"]))
                with LOCK:
                    LAST.update(frame=frame,Q=True,K=valid,received=now)
            except (OSError,ValueError):
                with LOCK:
                    LAST.update(Q=False)
            STOP.wait(1)


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def dispatch(self,method):
        path=self.path.split("?")[0]
        body={}
        if method=="POST":
            if self.headers.get("Sec-Fetch-Site")=="cross-site":
                raise ValueError("Origen de petición no admitido.")
            size=int(self.headers.get("Content-Length",0))
            if not 0<=size<=8192:
                raise ValueError("Petición demasiado grande.")
            body=json.loads(self.rfile.read(size) or b"{}")
        if self.server.asset:
            with self.server.state_lock:
                asset=self.server.asset
                if method=="GET" and path=="/sample":
                    return asset.sample()
                if method!="POST":
                    raise KeyError(path)
                if path=="/move": asset.move(body)
                elif path=="/reset": asset.reset()
                elif path=="/start": asset.play()
                elif path=="/pause": asset.pause()
                elif path=="/step": asset.step()
                else: raise KeyError(path)
                return asset.sample()
        if path=="/state" and method=="GET":
            with LOCK:
                return dict(LAST,stations=H.stations)
        if path=="/history" and method=="GET":
            with closing(sqlite3.connect(DB)) as db:
                return [dict(received=r,payload=json.loads(p)) for r,p in db.execute(
                    "SELECT received,payload FROM frames ORDER BY id DESC LIMIT 30")]
        if path=="/metrics" and method=="GET":
            return {p.stem:json.loads(p.read_text()) for p in DATA.glob("*validation.json")}
        if path in ("/reset","/start","/pause","/step","/move") and method=="POST":
            return request_asset(path,body)
        if path in ("/compare","/recommend") and method=="POST":
            with LOCK:
                if not LAST.get("Q") or not LAST.get("K"):
                    raise ValueError("Falta telemetría válida.")
                f=LAST["frame"]
            if path=="/recommend":
                qty=body.get("qty",3)
                if type(qty) is not int or not 1<=qty<=6 or f["order"]:
                    raise ValueError("Revisa la cantidad o reinicia el episodio.")
                t=datetime.fromisoformat(f["time"]).replace(tzinfo=None)
                best={"gain":0,"version":f["version"],"a":None,"b":None}
                for a,available in enumerate(f["stock"]):
                    for b,occupied in enumerate(f["stock"]):
                        if a==b or available<qty or f["caps"][b]-occupied<qty or H.delay(a,b)>30-f["minute"]:
                            continue
                        result=compare(H,t,f["stock"],f["caps"],a,b,qty,30-f["minute"])
                        if result["gain"]>best["gain"]:
                            best=dict(result,a=a,b=b,version=f["version"])
                return best
            a,b,n=[body[k] for k in ("a","b","qty")]
            if not all(type(x) is int for x in (a,b,n)) or not(0<=a<len(H.caps) and 0<=b<len(H.caps) and 1<=n<=6):
                raise ValueError("Revisa las estaciones y la cantidad (1–6).")
            if f["minute"]+H.delay(a,b)>30 or f["order"]:
                raise ValueError("El traslado queda fuera del episodio o ya hay una orden.")
            t=datetime.fromisoformat(f["time"]).replace(tzinfo=None)
            return dict(compare(H,t,f["stock"],f["caps"],a,b,n,30-f["minute"]),version=f["version"])
        if method=="GET" and path in ("/","/station.gltf","/slides","/ferry-map.json","/panel.js"):
            file={"/":"index.html","/station.gltf":"station.gltf","/slides":"slides.html",
                  "/ferry-map.json":"ferry-map.json","/panel.js":"panel.js"}[path]
            return (ROOT/"web"/file).read_bytes()
        raise KeyError(path)

    def serve(self,method):
        try:
            value=self.dispatch(method)
            status=200
        except (ValueError,TypeError,IndexError) as e:
            status,value=409,{"error":str(e)}
        except KeyError as e:
            status,value=404,{"error":str(e)}
        except OSError:
            status,value=503,{"error":"Activo desconectado."}
        binary=isinstance(value,bytes)
        content=value if binary else json.dumps(value,ensure_ascii=False).encode()
        self.send_response(status)
        mime={"/":"text/html","/slides":"text/html","/panel.js":"text/javascript"}.get(
            self.path.split("?")[0],"application/json") if binary else "application/json"
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        self.serve("GET")

    def do_POST(self):
        self.serve("POST")


def launch(port,asset,bind):
    srv=ThreadingHTTPServer((bind,port),Handler)
    srv.asset=asset
    srv.state_lock=threading.RLock()
    if asset:
        def clock():
            while True:
                time.sleep(.05)
                with srv.state_lock:
                    if asset.running and asset.phase()>=1: asset.step()
        threading.Thread(target=clock,daemon=True).start()
    else:
        threading.Thread(target=poll,daemon=True).start()
    return srv


if __name__=="__main__":
    arg=argparse.ArgumentParser()
    arg.add_argument("role",choices=["all","asset","twin"],nargs="?",default="all")
    arg.add_argument("--bind",default="127.0.0.1")
    arg.add_argument("--open",action="store_true",help="Abrir el panel al arrancar")
    args=arg.parse_args()
    H=History()
    if args.role in ("all","asset"):
        active=launch(8766,Asset(H),args.bind)
        if args.role=="asset": active.serve_forever()
        else: threading.Thread(target=active.serve_forever,daemon=True).start()
    if args.role in ("all","twin"):
        print("Panel en http://localhost:8765",flush=True)
        panel=launch(8765,None,args.bind)
        if args.open:
            import webbrowser
            threading.Timer(.5,webbrowser.open,args=("http://localhost:8765",)).start()
        panel.serve_forever()
