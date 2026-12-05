"""Evalúa los flujos en dos semanas posteriores; incluye intervalos sin viajes."""
import json
from statistics import mean
from datetime import datetime, timedelta
from collections import defaultdict
from model import History, counts
from prepare import DATA, SPLIT, END


def validate():
    h = History()
    errors = defaultdict(list)
    cache = {}
    t = datetime.fromisoformat(SPLIT)
    while t + timedelta(minutes=30) < datetime.fromisoformat(END):
        key = (t.weekday()<5, t.time())
        if key not in cache:
            samples = [counts(p, len(h.caps)) for p in h.scenarios(t)]
            cache[key] = [[mean(s[i][k] for s in samples) for k in (0,1)] for i in range(len(h.caps))]
        observed = counts(h.path(t),len(h.caps))
        previous = counts(h.path(t-timedelta(minutes=30)),len(h.caps))
        for i, actual in enumerate(observed):
            for k, kind in enumerate(("salidas","llegadas")):
                for name, estimate in (("modelo",cache[key][i][k]),("ultima_media_hora",previous[i][k]),("cero",0)):
                    errors[name+"_"+kind].append(abs(estimate-actual[k]))
        t += timedelta(minutes=30)
    report = {"inicio_prueba":SPLIT, "fin_exclusivo":END,"horizonte_min":30,
              "estacion_ventanas":len(errors["modelo_salidas"]),
              "MAE":{k:round(mean(e),4) for k,e in errors.items()}}
    (DATA/"validation.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print(json.dumps(report,indent=2))


if __name__ == "__main__":
    validate()
