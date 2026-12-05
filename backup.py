"""Copia o restaura el histórico SQLite con el servicio detenido."""
import argparse
import sqlite3
from pathlib import Path
from server import DB

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("op", choices=["copy","restore"])
    p.add_argument("file",type=Path)
    a=p.parse_args()
    src,dst=(DB,a.file) if a.op=="copy" else (a.file,DB)
    if not src.is_file() or src.resolve()==dst.resolve():
        p.error("Comprueba el origen y el destino.")
    dst.parent.mkdir(exist_ok=True,parents=True)
    with sqlite3.connect(src) as source, sqlite3.connect(dst) as target:
        source.execute("SELECT id,received,payload FROM frames LIMIT 1")
        source.backup(target)
        print(target.execute("PRAGMA integrity_check").fetchone()[0])
