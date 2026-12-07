"""Ensayo del operador en Chrome mediante el protocolo W3C WebDriver."""
import json
import shutil
import subprocess
import tempfile
import time
import urllib.request
from urllib.error import URLError


def main():
    driver = shutil.which("chromedriver")
    if driver is None:
        raise RuntimeError("Esta prueba de navegador requiere Chrome y ChromeDriver.")
    base = "http://127.0.0.1:9515"
    def command(path, body=None, method=None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(base + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req,timeout=60 if path=="/session" else 12) as res:
            return json.load(res)["value"]
    def wait(fn):
        for _ in range(100):
            try:
                value = fn()
                if value:
                    return value
            except URLError:
                pass
            time.sleep(.15)
        raise AssertionError("El navegador no alcanzó el estado esperado.")
    with tempfile.TemporaryDirectory() as profile:
        proc = subprocess.Popen([driver,"--port=9515"])
        session = None
        try:
            wait(lambda:command("/status").get("ready"))
            caps = {"browserName":"chrome","goog:chromeOptions":{"args":[
                "--headless=new","--no-sandbox","--disable-dev-shm-usage","--window-size=1280,950",
                "--user-data-dir="+profile]}}
            session = command("/session",{"capabilities":{"alwaysMatch":caps}})["sessionId"]
            path = "/session/"+session
            def js(script):
                return command(path+"/execute/sync",{"script":script,"args":[]})
            command(path+"/url",{"url":"http://127.0.0.1:8765/"})
            wait(lambda:js("return document.querySelectorAll('#station-pins g').length===10"))
            js("document.querySelector('[data-cmd=reset]').click()")
            wait(lambda:js("return document.querySelector('#clock').textContent.includes('minuto 0/30')"))
            assert js("return document.querySelector('#moving-bikes').childElementCount")==0
            assert js("return document.querySelectorAll('#feed li').length") == 0
            js("document.querySelector('#station-pins g:nth-child(2)').dispatchEvent(new MouseEvent('click'))")
            assert "Steuart" in js("return document.querySelector('#station').textContent")
            assert js("return document.querySelectorAll('#scene .occupied svg').length") == 1
            js("Array.from(document.querySelectorAll('button')).find(b=>b.textContent.includes('Buscar el mejor')).click()")
            wait(lambda:js("return !document.querySelector('#accept').disabled"))
            assert "7.4" in js("return document.querySelector('#result').textContent")
            js("document.querySelector('#accept').click()")
            wait(lambda:js("return document.querySelector('#cargo').textContent==='3'"))
            assert js("return document.querySelectorAll('#feed [data-kind=load]').length") == 1
            assert js("return document.querySelector('#van').getAttribute('visibility')") == "visible"
            parked=js("return document.querySelector('#van').getAttribute('transform')")
            js("document.querySelector('[data-cmd=start]').click()")
            wait(lambda:js("return document.querySelector('#van').getAttribute('transform')") != parked)
            wait(lambda:js("return document.querySelector('#cargo').textContent==='0'"))
            assert js("return document.querySelectorAll('#scene .occupied svg').length") == 4
            assert js("return document.querySelectorAll('#feed [data-kind=unload]').length") == 1
            wait(lambda:js("return document.querySelector('#moving-bikes').childElementCount>=2"))
            js("document.querySelector('[data-bike=\"334\"]').dispatchEvent(new MouseEvent('click'))")
            for field in ("Elena","18:03","Clay at Battery"):
                assert field in js("return document.querySelector('#ride-info').textContent")
            assert "Elena" in js("return document.querySelector('#feed').textContent")
            position=js("return document.querySelector('[data-bike=\"334\"]').getAttribute('transform')")
            wait(lambda:js("return document.querySelector('[data-bike=\"334\"]').getAttribute('transform')")!=position)
            js("document.querySelector('#show-rides').click()")
            assert js("return document.querySelector('#moving-bikes').childElementCount")==0
            js("document.querySelector('#show-rides').click()")
            wait(lambda:js("return !!document.querySelector('#feed [data-kind=pickup], #feed [data-kind=return]')"))
            js("document.querySelector('[data-cmd=reset]').click()")
            wait(lambda:js("return document.querySelectorAll('#feed li').length===0"))
            assert js("return document.querySelector('#van').getAttribute('visibility')") == "hidden"
            assert js("return document.querySelector('#moving-bikes').childElementCount")==0
            for _ in range(19):
                js("document.querySelector('[data-cmd=step]').click()")
                wait(lambda:js("return document.querySelector('#clock').textContent").endswith(f"minuto {_+1}/30"))
            js("document.querySelector('[data-bike=\"327\"]').dispatchEvent(new MouseEvent('click'))")
            assert "18:19" in js("return document.querySelector('#ride-info').textContent")
            for minute in (20,21):
                js("document.querySelector('[data-cmd=step]').click()")
                wait(lambda:js("return document.querySelector('#clock').textContent").endswith(f"minuto {minute}/30"))
            assert not js("return !!document.querySelector('[data-bike=\"327\"]')")
            command(path+"/url",{"url":"http://127.0.0.1:8765/slides"})
            js("document.querySelector('#next').click()")
            assert "2 / 7" in js("return document.querySelector('#counter').textContent")
            print("Panel comprobado en Chrome: mapa, recomendación, autorización, tránsito y diapositivas.")
        finally:
            if session:
                command("/session/"+session,method="DELETE")
            proc.terminate()
            proc.wait(timeout=10)


if __name__=="__main__":
    main()
