"""Accesos de Macro Deck al catálogo validado. Sin rutas ni SQL del cliente."""
from http.client import HTTPConnection
from pathlib import Path
import os
import sys
import time

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "BLOQUE_3"))
import servidor as lab

FORMATOS = ("csv", "parquet")
lab.PUERTO = 17434
lab.HOST = f"127.0.0.1:{lab.PUERTO}"
lab.ORIGEN = "http://" + lab.HOST
MARCA = b"BI74-LAB-DUCKDB-CSV-PARQUET-1"
INICIO = b"""
if (location.pathname === "/csv" || location.pathname === "/parquet") {
  id("motor").value = "duckdb";
  id("origen").value = location.pathname.slice(1);
  invalidar();
  id("controles").requestSubmit();
}
"""


def activo():
    conexion = HTTPConnection(lab.HOST, timeout=18)
    try:
        conexion.request("GET", "/laboratorio-bi")
        resp = conexion.getresponse()
        return resp.status == 200 and resp.read(len(MARCA)+1) == MARCA
    except ConnectionRefusedError:
        return False
    finally:
        conexion.close()


def abrir(formato):
    lab.lab.exigir(formato in FORMATOS, "Formato fuera del catálogo")
    destino = lab.ORIGEN + "/" + formato
    if activo():
        os.startfile(destino)
        return
    lab.lab.referencias("duckdb")
    with lab.Laboratorio() as servidor:
        servidor.recursos["/laboratorio-bi"] = (MARCA, "text/plain")
        codigo, tipo = servidor.recursos["/panel.js"]
        servidor.recursos["/panel.js"] = (codigo + INICIO, tipo)
        for nombre in FORMATOS:
            servidor.recursos["/" + nombre] = servidor.recursos["/"]
        os.startfile(destino)
        fin = time.monotonic() + 3600
        while time.monotonic() < fin:
            servidor.handle_request()


if __name__ == "__main__":
    lab.lab.exigir(len(sys.argv) == 2, "Indica csv o parquet")
    abrir(sys.argv[1])
