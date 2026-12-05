"""Prueba de aceptación sobre los dos contenedores ya desplegados."""
import json
import time
import urllib.request

BASE="http://127.0.0.1:8765"


def call(path, body=None):
    raw=None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen(BASE+path,data=raw,timeout=10) as res:
        return json.load(res)


def main():
    for _ in range(60):
        try:
            if call("/state").get("Q"):
                break
        except OSError:
            pass
        time.sleep(1)
    else:
        raise RuntimeError("Sin telemetría tras 60 segundos")
    init=call("/reset",{})
    for _ in range(30):
        if call("/state")["frame"]["version"]==init["version"]:
            break
        time.sleep(.15)
    p=call("/recommend",{"qty":3})
    assert p["gain"]==7.4 and (p["a"],p["b"])==(0,1),p
    action=dict(a=0,b=1,qty=3,key="deployment",version=p["version"])
    assert call("/move",action)["cargo"]==3
    assert call("/move",action)["cargo"]==3
    for _ in range(30):
        final=call("/step",{})
    assert (final["ref_score"],final["score"],final["cargo"])==(23,0,0),final
    assert call("/metrics")["stock_validation"]["pares"]==6510
    assert call("/history")
    with urllib.request.urlopen(BASE+"/station.gltf") as response:
        assert json.load(response)["asset"]["version"]=="2.0"
    for path in ("/","/slides"):
        with urllib.request.urlopen(BASE+path) as response:
            assert b"<html" in response.read().lower()
    print("Telemetría, recomendación, orden, histórico, maqueta y defensa correctos. Resultado 23 frente a 0.")


if __name__=="__main__":
    main()
