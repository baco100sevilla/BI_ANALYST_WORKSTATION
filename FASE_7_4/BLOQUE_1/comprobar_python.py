"""Cotejo local del ensayo SQLite de 7.4 con el CSV sintético y Python estándar."""

import csv
import hashlib
import json
import sqlite3
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path


RAIZ = Path(__file__).resolve().parent
CSV = RAIZ / "datos/ventas_sinteticas.csv"
REF = RAIZ / "datos/referencia.json"
FUENTES = ("analitica.py", "analizar", "prueba.py", "datos/ventas_sinteticas.csv",
           "datos/referencia.json", "sql/total_ventas.sql", "sql/ventas_por_periodo.sql",
           "sql/nulos.sql", "sql/huerfanas.sql", "sql/conciliacion.sql")


def huella(ruta):
    with ruta.open("rb") as archivo:
        return hashlib.file_digest(archivo, "sha256").hexdigest()


def inventario():
    resultado = {}
    for nombre in FUENTES:
        ruta = RAIZ / nombre
        if ruta.is_symlink() or ruta.resolve() != ruta or not ruta.is_file():
            raise ValueError(f"Origen fuera del bloque o ausente: {nombre}")
        resultado[nombre] = huella(ruta)
    return resultado


def calcular():
    """Calcula sin usar el lector del motor, SQL ni sus constantes de resultados."""
    ref = json.loads(REF.read_text(encoding="utf-8"))
    clientes = set(ref["clientes"])
    campos = ["venta_id", "fecha", "cliente_id", "importe_centimos"]
    por_mes = defaultdict(list)
    nulos = Counter()
    huerfanas = Counter()
    ids = set()
    with CSV.open(encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo, strict=True)
        if lector.fieldnames != campos:
            raise ValueError("Cabecera inesperada")
        for fila in lector:
            if None in fila or None in fila.values() or len(ids) >= 10_000:
                raise ValueError("Ancho o volumen fuera del ensayo")
            datos = {k: v.strip() for k, v in fila.items()}
            nulos.update(k for k, v in datos.items() if not v)
            if not datos["venta_id"] or datos["venta_id"] in ids:
                raise ValueError("Identificador de venta vacío o repetido")
            ids.add(datos["venta_id"])
            cliente = datos["cliente_id"]
            if cliente and cliente not in clientes:
                huerfanas[cliente] += 1
            mes = date.fromisoformat(datos["fecha"]).strftime("%Y-%m")
            valor = datos["importe_centimos"]
            por_mes[mes].append(int(valor) if valor else None)

    def agregado(valores):
        medidos = [n for n in valores if n is not None]
        return len(valores), len(medidos), sum(medidos) if medidos else None

    periodo = ref["periodo"]
    filas, medidos, ventas = agregado(por_mes.get(periodo, []))
    objetivo = ref["ventas_centimos"]
    diferencia = None
    if not filas:
        estado = "sin_datos"
    elif filas != medidos:
        estado = "incompleto"
    else:
        diferencia = ventas - objetivo
        estado = "descuadre" if diferencia else "conciliado"
    return {
        "total_ventas": [agregado([n for mes in por_mes.values() for n in mes])],
        "ventas_por_periodo": [(m, *agregado(v)) for m, v in sorted(por_mes.items())],
        "nulos": [(campo, nulos[campo]) for campo in campos],
        "huerfanas": sorted(huerfanas.items()),
        "conciliacion": [(periodo, filas, medidos, ventas, objetivo, diferencia, estado)],
    }


def verificar():
    if not __debug__ or not sys.flags.dont_write_bytecode or not sys.flags.isolated:
        raise RuntimeError("Ejecuta con python -I -B y sin optimizar")
    antes = inventario()
    if antes["datos/ventas_sinteticas.csv"] != "66b124364dcc7c1fd909c19608afffa1f12c46eeba034c1245948893ed085f7a":
        raise ValueError("La muestra sintética difiere del lote autorizado")
    if antes["datos/referencia.json"] != "0b9a9b4ec44f2a78b1ed72cb6b120d9e7789a88d29967caad5f34fd3b1eeb682":
        raise ValueError("Se modificó la referencia sintética")
    sys.path.insert(0, str(RAIZ))
    import prueba

    python = calcular()
    cotejo = {}
    with tempfile.TemporaryDirectory(prefix="bi74-sintetico-") as tmp:
        carpeta = Path(tmp)
        registro = prueba.validar(carpeta / "ensayo.sqlite3", carpeta / "exportacion")
        lote = carpeta / "exportacion" / registro["lote_exportado"]
        if {p.name for p in lote.iterdir()} != {f"{k}.csv" for k in python}:
            raise AssertionError("El lote no contiene exactamente las cinco salidas")
        for nombre, filas in python.items():
            ruta = lote / (nombre + ".csv")
            with ruta.open(encoding="utf-8-sig", newline="") as entrada:
                columnas, *reales = csv.reader(entrada, strict=True)
            if huella(ruta) != registro["sha256_csv"][ruta.name]:
                raise AssertionError(f"Huella no coincidente: {nombre}")
            esperadas = [["" if x is None else str(x) for x in fila] for fila in filas]
            if reales != esperadas or any(len(f) != len(columnas) for f in reales):
                raise AssertionError(f"Discrepancia SQLite/Python: {nombre}")
            cotejo[nombre] = {"columnas": columnas, "filas": filas, "sha256_csv": huella(ruta)}

    if carpeta.exists() or inventario() != antes:
        raise AssertionError("Revisar temporales o conservación de entradas")
    return {
        "fecha_local": datetime.now().astimezone().isoformat(timespec="seconds"),
        "plataforma": sys.platform, "python": sys.version.split()[0], "sqlite": sqlite3.sqlite_version,
        "fuentes_sha256": antes, "consultas_conciliadas": cotejo,
        "carga_y_consultas_ms": registro["pared_carga_y_consultas_ms"],
        "csv_identicos_entre_pasadas": True, "temporales_retirados": True,
        "originales_intactos": True, "veredicto": "APTO",
    }


if __name__ == "__main__":
    print(json.dumps(verificar(), indent=2, ensure_ascii=False))
