"""Presentación local del monitor de fase 7.1. Solo lee su historial."""

from collections import Counter
import base64
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile

FASE = Path(__file__).resolve().parents[1]
MOTOR = FASE.parent / "FASE_7_1"
sys.path.insert(0, str(MOTOR))

from dominio import ErrorMonitor, TERMINALES, fecha_utc, utc, uuid_id
from informes import proyectar
from repositorio import MAX_INFORME, NOMBRE_BASE, conexion, dispositivo, transaccion
from sistema import bloqueo, carpeta_operativa, json_estricto, ruta_local, temporal

MAX_RUNS = 10_000
TEMPLATE = FASE / "dashboard"
INICIO = "1970-01-01T00:00:00.000Z"
FIN = "9999-12-31T23:59:59.999Z"


def reportes(dispositivo_id, corridas, capturado, desde=INICIO, hasta=FIN):
    coleccion = []
    for offset in range(0, len(corridas), MAX_INFORME):
        lote = corridas[offset:offset + MAX_INFORME]
        totales = Counter(r["estado"] for r in lote)
        coleccion.append({
            "schema_version": 1, "informe_id": uuid_id(), "dispositivo_id": dispositivo_id,
            "generado_utc": capturado,
            "ventana": {"desde_utc": desde, "hasta_utc": hasta, "referencia": "resuelto_utc"},
            "intentos_por_estado": {e: totales[e] for e in TERMINALES}, "ejecuciones": lote,
        })
    return coleccion


def instantanea(carpeta=None, modo="local", *, sintetica=False):
    if modo not in ("local", "portatil", "demo"):
        raise ErrorMonitor("modalidad_invalida")
    captura = utc()
    salida = {"panel_version": 1, "modo": modo, "capturado_utc": captura, "reportes": [],
              "abiertas": [], "dispositivo_id": None, "parcial": False, "sintetica": sintetica,
              "configurada": carpeta is not None}
    if carpeta is None:
        return salida
    ruta = carpeta_operativa(carpeta) / NOMBRE_BASE
    with conexion(ruta) as db, transaccion(db):
        origen = dispositivo(db)
        filas = db.execute(
            """SELECT * FROM ejecuciones
               ORDER BY coalesce(resuelto_utc, registrado_utc) DESC, id LIMIT ?""",
            (MAX_RUNS + 1,),
        ).fetchall()
        captura = utc()
        cerradas = []
        abiertas = []
        for fila in filas[:MAX_RUNS]:
            proyeccion = proyectar(db, fila)
            if fila["estado"] in TERMINALES:
                cerradas.append(proyeccion)
            elif modo in ("local", "demo"):
                abiertas.append({
                    "dispositivo_id": origen, "registrado_utc": fila["registrado_utc"],
                    "ejecucion": proyeccion,
                })
        salida.update(dispositivo_id=origen, capturado_utc=captura,
                      reportes=reportes(origen, cerradas, captura), abiertas=abiertas,
                      parcial=len(filas) > MAX_RUNS)
    return salida


def escapar_json(datos):
    texto = json.dumps(datos, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return texto.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")


def renderizar(datos, *, script_adicional=""):
    plantilla = (TEMPLATE / "estructura.html").read_text(encoding="utf-8")
    estilos = (TEMPLATE / "estilos.css").read_text(encoding="utf-8")
    app = "\n".join((TEMPLATE / nombre).read_text(encoding="utf-8")
                    for nombre in ("contrato.js", "aplicacion.js"))
    if script_adicional:
        app += "\n" + script_adicional
    sha = base64.b64encode(hashlib.sha256(app.encode("utf-8")).digest()).decode("ascii")
    partes = {"%%HASH%%": sha, "%%ESTILOS%%": estilos, "%%DATOS%%": escapar_json(datos), "%%APLICACION%%": app}
    for marca, contenido in partes.items():
        if plantilla.count(marca) != 1:
            raise ErrorMonitor("plantilla_invalida")
        plantilla = plantilla.replace(marca, contenido)
    return plantilla


def publicar(contenido, destino):
    with temporal(destino) as provisional:
        provisional.write_text(contenido, encoding="utf-8", newline="\n")


def cortar(datos, desde, hasta):
    if fecha_utc(desde) >= fecha_utc(hasta):
        raise ErrorMonitor("ventana_invalida")
    runs = [r for j in datos["reportes"] for r in j["ejecuciones"] if desde <= r["resuelto_utc"] < hasta]
    return {
        **datos, "modo": "portatil", "parcial": True, "abiertas": [],
        "reportes": reportes(datos["dispositivo_id"], runs, datos["capturado_utc"], desde, hasta) or [{
            "schema_version": 1, "informe_id": uuid_id(), "dispositivo_id": datos["dispositivo_id"],
            "generado_utc": datos["capturado_utc"], "ventana": {
                "desde_utc": desde, "hasta_utc": hasta, "referencia": "resuelto_utc",
            }, "intentos_por_estado": dict.fromkeys(TERMINALES, 0), "ejecuciones": [],
        }],
    }


def proteger_csv(valor):
    if isinstance(valor, str) and (valor.startswith(("\t", "\r", "\n")) or
                                  valor.lstrip().startswith(("=", "+", "-", "@"))):
        return "'" + valor
    return valor


def csv_intercambio(datos):
    buffer = io.StringIO(newline="")
    escritor = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
    escritor.writerow((
        "alcance", "datos_sinteticos", "ejecucion_id", "dispositivo_id", "proceso_id", "estado",
        "inicio_utc", "fin_utc", "resuelto_utc", "duracion_ms", "leidos", "aceptados",
        "rechazados", "incidencias", "intento", "reejecucion_de",
    ))
    for informe in datos["reportes"]:
        for r in informe["ejecuciones"]:
            escritor.writerow(map(proteger_csv, (
                "parcial" if datos["parcial"] else "captura",
                "sí" if datos["sintetica"] else "no", r["ejecucion_id"], informe["dispositivo_id"],
                r["proceso_id"], r["estado"], r["inicio_utc"], r["fin_utc"], r["resuelto_utc"],
                r["duracion_ms"], r["registros"]["leidos"], r["registros"]["aceptados"],
                r["registros"]["rechazados"], r["incidencia_total"], r["intento"], r["reejecucion_de"],
            )))
    return "\ufeff" + buffer.getvalue()


def exportar_archivos(datos, formato, carpeta):
    carpeta = ruta_local(carpeta)
    carpeta.mkdir(exist_ok=True)
    alcance = "parcial" if datos["parcial"] else "captura"
    prefijo = f"ETL-{'demo-' if datos['sintetica'] else ''}{alcance}"
    if formato == "json":
        archivos = [(f"{prefijo}-{j['informe_id']}.json", json.dumps(j, indent=2, allow_nan=False) + "\n")
                    for j in datos["reportes"]]
    elif formato == "csv":
        archivos = [(f"{prefijo}-{uuid_id()}.csv", csv_intercambio(datos))]
    else:
        archivos = [(f"{prefijo}-{uuid_id()}.html", renderizar(datos))]
    for nombre, contenido in archivos:
        publicar(contenido, carpeta / nombre)
    return [carpeta / nombre for nombre, _ in archivos]


