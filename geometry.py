"""Genera una maqueta glTF 2.0 autocontenida con nodos de anclaje identificados."""
import base64
import json
import struct
from prepare import DATA,ROOT

vertices=[(x,y,z) for x in (-.35,.35) for y in (0,1.3) for z in (-.35,.35)]
indices=[0,1,3,0,3,2,4,6,7,4,7,5,0,4,5,0,5,1,2,3,7,2,7,6,0,2,6,0,6,4,1,5,7,1,7,3]
buf=b"".join(struct.pack("<3f",*v) for v in vertices)+bytes(indices)
nodes=[{"name":"Bay Area Bike Share","children":[1]},{"name":"Ferry Building","children":[]}]
for s in json.loads((DATA/"stations.json").read_text()):
    index=len(nodes)
    nodes[1]["children"].append(index)
    station={"name":s["name"],"translation":[round((s["lon"]+122.394203)*88000,2),0,round(-(s["lat"]-37.795392)*111200,2)],
             "extras":{"id":s["id"],"tag":f"SF.{s['id']}.bikes","capacity":s["cap"]},"children":[]}
    nodes.append(station)
    for k in range(s["cap"]):
        station["children"].append(len(nodes))
        nodes.append({"name":f"SF.{s['id']}.D{k+1:02}","mesh":0,"translation":[k%8*1.1,0,k//8*1.4]})
gltf=dict(asset={"version":"2.0","generator":"Proyecto Gemelos Digitales"},scene=0,scenes=[{"nodes":[0]}],
          nodes=nodes,meshes=[{"primitives":[{"attributes":{"POSITION":0},"indices":1,"material":0}]}],
          materials=[{"doubleSided":True,"pbrMetallicRoughness":{"baseColorFactor":[.17,.54,.49,1]}}],
          buffers=[{"byteLength":len(buf),"uri":"data:application/octet-stream;base64,"+base64.b64encode(buf).decode()}],
          bufferViews=[{"buffer":0,"byteOffset":0,"byteLength":96},{"buffer":0,"byteOffset":96,"byteLength":36}],
          accessors=[{"bufferView":0,"componentType":5126,"count":8,"type":"VEC3","min":[-.35,0,-.35],"max":[.35,1.3,.35]},
                     {"bufferView":1,"componentType":5121,"count":36,"type":"SCALAR","min":[0],"max":[7]}])
(ROOT/"web"/"station.gltf").write_text(json.dumps(gltf,separators=(",",":")),encoding="utf8")
