import json
import sqlite3
import tempfile
import threading
import time
import unittest
import urllib.request
from urllib.error import HTTPError
from pathlib import Path
from unittest.mock import patch
from datetime import datetime
import server
from asset import Asset
from model import History, simulate, compare
from prepare import DATA, ROOT


class ModelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=History()

    def test_inventory(self):
        self.assertEqual(len(set(self.h.index)),10)
        self.assertTrue(all(c>0 for c in self.h.caps))

    def test_training_partition(self):
        self.assertEqual(len(self.h.train),42)
        self.assertLess(max(self.h.train).isoformat(),"2016-02-15")
        self.assertEqual(len(self.h.scenarios(datetime(2016,2,17,8))),30)

    def test_limits_and_transit(self):
        empty=[[] for _ in range(3)]
        self.assertEqual(simulate([3,0],[3,3],empty[:1],(0,1,3,2)),([0,0],[1,1],3))
        self.assertEqual(simulate([3,0],[3,3],empty,(0,1,3,2)),([0,3],[3,3],0))
        self.assertEqual(simulate([0],[1],[[(0,-1),(0,1),(0,1)]])[0],[1])

    def test_no_room_at_arrival(self):
        path=[[(1,1)],[]]
        stock,_,cargo=simulate([3,0],[3,1],path,(0,1,1,1))
        self.assertEqual((stock,cargo),([2,1],1))

    def test_same_scenarios(self):
        a=Asset(self.h)
        args=(self.h,a.begin,a.stock,a.caps,1,0,1)
        if a.stock[1]<1 or a.stock[0]>=a.caps[0]:
            args=(self.h,a.begin,[5]*10,a.caps,1,0,1)
        r=compare(*args)
        self.assertEqual(r,compare(*args))
        self.assertAlmostEqual(r["before"]-r["after"],r["gain"],delta=.02)

    def test_version_and_idempotence(self):
        asset=Asset(self.h)
        asset.stock=[5]*10
        action=dict(version=asset.sample()["version"],a=1,b=0,qty=3,key="test")
        asset.move(action)
        asset.move(action)
        self.assertEqual(asset.cargo,3)
        self.assertEqual(asset.stock[1],2)
        with self.assertRaises(ValueError):
            asset.move(dict(action,key="otra"))

    def test_episode_activity(self):
        asset=Asset(self.h)
        asset.stock[0]=0
        asset.path[0]=[(0,-1),(0,1),(0,-1)]
        asset.step()
        self.assertEqual([e["kind"] for e in asset.activity],["return","pickup"])
        asset.reset()
        self.assertEqual(asset.activity,[])

    def test_tracking_follows_effective_rides(self):
        asset=Asset(self.h)
        observed={}
        for minute in range(31):
            observed[minute]=[r["bike"] for r in asset.sample()["cycling"]]
            asset.step()
        self.assertEqual(observed[0],[])
        self.assertCountEqual(observed[3],[334,506])
        self.assertNotIn(506,observed[15])
        self.assertIn(327,observed[19])
        self.assertNotIn(327,observed[21])
        self.assertCountEqual(observed[30],[400,391])
        self.assertEqual(sum(e["kind"]=="pickup" and "bike" in e for e in asset.activity),9)
        self.assertEqual([e["kind"] for e in asset.activity if e.get("bike")==327],["pickup","return"])
        asset.reset()
        for _ in range(18):
            asset.step()
        asset.stock[self.h.index[75]]=0
        asset.step()
        self.assertNotIn(327,[r["bike"] for r in asset.sample()["cycling"]])

    def test_replay(self):
        a=Asset(self.h)
        for _ in range(36):
            a.step()
        self.assertEqual((a.minute,a.stock,a.score),(30,a.ref,a.ref_score))
        self.assertFalse(a.running)

    def test_gltf_links(self):
        nodes=json.loads((ROOT/"web/station.gltf").read_text())["nodes"]
        stations=[n for n in nodes if "extras" in n]
        self.assertEqual({n["extras"]["id"] for n in stations},set(self.h.index))
        for s in stations:
            self.assertEqual(len(s["children"]),s["extras"]["capacity"])

    def test_real_validation(self):
        r=json.loads((DATA/"validation.json").read_text())
        self.assertEqual(r["estacion_ventanas"],6710)
        for kind in ("salidas","llegadas"):
            self.assertLess(r["MAE"]["modelo_"+kind],r["MAE"]["ultima_media_hora_"+kind])


class ServiceTest(unittest.TestCase):
    def test_cycle_and_outage(self):
        with tempfile.TemporaryDirectory() as temp:
            server.DB=Path(temp)/"history.db"
            server.H=History()
            asset=server.launch(0,Asset(server.H),"127.0.0.1")
            server.ASSET="http://127.0.0.1:"+str(asset.server_port)
            threading.Thread(target=asset.serve_forever,daemon=True).start()
            twin=server.launch(0,None,"127.0.0.1")
            threading.Thread(target=twin.serve_forever,daemon=True).start()
            base="http://127.0.0.1:"+str(twin.server_port)
            def call(path,body=None):
                raw=None if body is None else json.dumps(body).encode()
                with urllib.request.urlopen(base+path,data=raw,timeout=4) as res:
                    return json.load(res)
            def wait_state(test):
                for _ in range(50):
                    state=call("/state")
                    if test(state): return state
                    time.sleep(.1)
                self.fail("No se recibió el estado esperado")
            try:
                state=wait_state(lambda s:s.get("Q"))
                f=state["frame"]
                a=next(i for i,v in enumerate(f["stock"]) if v>0)
                b=next(i for i,v in enumerate(f["stock"]) if i!=a and v<f["caps"][i])
                params=dict(a=a,b=b,qty=1)
                cand=call("/compare",params)
                req=dict(params,key="http",version=cand["version"])
                self.assertEqual(call("/move",req)["cargo"],1)
                self.assertEqual(call("/move",req)["cargo"],1)
                for _ in range(cand["delay"]): call("/step",{})
                self.assertTrue(call("/history"))
                self.assertIn("validation",call("/metrics"))
                call("/reset",{})
                asset.shutdown()
                asset.server_close()
                state=wait_state(lambda s:s.get("Q") is False)
                self.assertIn("frame",state)
                with self.assertRaises(HTTPError): call("/compare",params)
            finally:
                twin.shutdown()
                twin.server_close()
                asset.server_close()
                server.STOP.set()
                time.sleep(1.1)


if __name__=="__main__":
    unittest.main(verbosity=2)
