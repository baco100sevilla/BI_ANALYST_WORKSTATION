"""Consultas y conciliación sobre CSV sintéticos en SQLite privado."""

import argparse
from contextlib import closing
import csv
from datetime import date
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import time
from uuid import uuid4


RAIZ = Path(__file__).resolve().parent
DATOS = RAIZ / "datos"
MUESTRA = "ventas_sinteticas.csv"
BASE = RAIZ / "analitica.sqlite3"
APP_ID = 0x42493734
MAX_FILAS = 10_000
CABECERA = ("venta_id", "fecha", "cliente_id", "importe_centimos")
TABLAS = ("ventas", "clientes", "referencia_kpi")
CONSULTAS = {
    "3": ("Total de ventas", "total_ventas"),
    "4": ("Ventas por periodo", "ventas_por_periodo"),
    "5": ("Detectar nulos", "nulos"),
    "6": ("Detectar claves huérfanas", "huerfanas"),
    "7": ("Conciliar KPI", "conciliacion"),
}
ESQUEMA = (
    """CREATE TABLE ventas (
        venta_id TEXT PRIMARY KEY NOT NULL, fecha TEXT NOT NULL,
        cliente_id TEXT, importe_centimos INTEGER
    ) STRICT""",
    "CREATE TABLE clientes (cliente_id TEXT PRIMARY KEY NOT NULL) STRICT",
    """CREATE TABLE referencia_kpi (
        periodo TEXT PRIMARY KEY NOT NULL, ventas_centimos INTEGER NOT NULL
    ) STRICT""",
)


def ventas_csv(ruta):
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        lector = csv.reader(archivo, strict=True)
        if tuple(next(lector, ())) != CABECERA:
            raise ValueError(f"Cabecera esperada: {', '.join(CABECERA)}")
        for numero, fila in enumerate(lector, 1):
            if numero > MAX_FILAS:
                raise ValueError(f"Máximo de {MAX_FILAS} filas por lote.")
            if len(fila) != len(CABECERA):
                raise ValueError(f"Registro {numero}: número de columnas inválido.")
            venta, fecha, cliente, importe = (celda.strip() for celda in fila)
            try:
                if (
                    not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}", venta)
                    or date.fromisoformat(fecha).isoformat() != fecha
                    or (cliente and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}", cliente))
                    or (importe and not re.fullmatch(r"-?[0-9]{1,10}", importe))
                ):
                    raise ValueError
            except ValueError:
                raise ValueError(f"Registro {numero}: identificador, fecha o importe inválido.") from None
            yield venta, fecha, cliente or None, int(importe) if importe else None


def identificar(db):
    return db.execute("PRAGMA application_id").fetchone()[0], db.execute("PRAGMA user_version").fetchone()[0]


def archivo_local(ruta):
    if ruta.is_symlink() or ruta.parent.resolve() != ruta.parent:
        raise ValueError("El archivo debe estar en el directorio privado del módulo.")
    return ruta


def cargar(base, nombre):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\.csv", nombre):
        raise ValueError("Selecciona un nombre CSV de la carpeta datos.")
    ruta = archivo_local(DATOS / nombre)
    if not ruta.is_file() or ruta.stat().st_size > 2 * 1024 * 1024:
        raise ValueError("El CSV debe existir en datos y ocupar hasta 2 MiB.")
    ref = json.loads((DATOS / "referencia.json").read_text(encoding="utf-8"))
    with closing(sqlite3.connect(archivo_local(base))) as db, db:
        db.execute("BEGIN IMMEDIATE")
        version = identificar(db)
        if version == (0, 0) and not db.execute("SELECT 1 FROM sqlite_schema LIMIT 1").fetchone():
            for sentencia in ESQUEMA:
                db.execute(sentencia)
            db.execute(f"PRAGMA application_id = {APP_ID}")
            db.execute("PRAGMA user_version = 1")
        elif version != (APP_ID, 1):
            raise ValueError("La base existente pertenece a otro módulo o versión.")
        for tabla in TABLAS:
            db.execute(f"DELETE FROM {tabla}")
        db.executemany("INSERT INTO clientes VALUES (?)", ((c,) for c in ref["clientes"]))
        db.execute("INSERT INTO referencia_kpi VALUES (?, ?)", (ref["periodo"], ref["ventas_centimos"]))
        cantidad = db.executemany("INSERT INTO ventas VALUES (?, ?, ?, ?)", ventas_csv(ruta)).rowcount
        if not cantidad:
            raise ValueError("El CSV necesita al menos una venta.")
        return cantidad


def abrir(base):
    if not base.is_file():
        raise ValueError("Carga primero un CSV sintético con la opción 1.")
    db = sqlite3.connect(archivo_local(base).as_uri() + "?mode=ro", uri=True)
    try:
        if identificar(db) != (APP_ID, 1):
            raise ValueError("Base analítica incompatible. Usa la base de este módulo.")
        db.execute("PRAGMA query_only = ON")
        return db
    except BaseException:
        db.close()
        raise


def consultar(db, nombre):
    cursor = db.execute((RAIZ / "sql" / (nombre + ".sql")).read_text(encoding="utf-8"))
    return tuple(c[0] for c in cursor.description), cursor.fetchall()


def exportar(resultados, carpeta):
    if carpeta.is_symlink() or carpeta.parent.resolve() != carpeta.parent:
        raise ValueError("La carpeta de exportación contiene enlaces.")
    carpeta.mkdir(exist_ok=True)
    destino = carpeta / f"consultas-{uuid4()}"
    with tempfile.TemporaryDirectory(prefix=".exportacion-", dir=carpeta) as temporal:
        lote = Path(temporal) / "csv"
        lote.mkdir()
        for nombre, (columnas, filas) in resultados.items():
            with (lote / (nombre + ".csv")).open("x", encoding="utf-8-sig", newline="") as archivo:
                escritor = csv.writer(archivo)
                escritor.writerow(columnas)
                escritor.writerows(filas)
        lote.rename(destino)
    return destino


def consultas(db):
    # Las cinco consultas leen el mismo corte, incluso si hay otra sesión abierta.
    with db:
        db.execute("BEGIN")
        return {nombre: consultar(db, nombre) for _, nombre in CONSULTAS.values()}


def tabla(columnas, filas):
    print(" | ".join(columnas))
    for fila in filas[:20]:
        print(" | ".join("—" if dato is None else str(dato) for dato in fila))
    if not filas:
        print("Sin resultados.")
    elif len(filas) > 20:
        print(f"Se muestran 20 de {len(filas)} filas. La exportación incluye todas.")


def menu(destino):
    while True:
        print("\nBI ANDROID WORKSTATION · Análisis SQL · Datos sintéticos")
        print("1. Cargar CSV\n2. Explorar tablas y tipos")
        for numero, (titulo, _) in CONSULTAS.items():
            print(f"{numero}. {titulo}")
        print("8. Exportar las cinco consultas a CSV\n9. Salir")
        opcion = input("Opción › ").strip()
        if opcion == "9":
            return
        try:
            if opcion == "1":
                nombre = input(f"CSV sintético en datos [Enter para {MUESTRA}] › ").strip()
                print(f"Lote cargado: {cargar(BASE, nombre or MUESTRA):,} filas.")
            elif opcion == "2":
                with closing(abrir(BASE)) as db:
                    for nombre in TABLAS:
                        print(f"\n{nombre}")
                        filas = [(r[1], r[2]) for r in db.execute(f"PRAGMA table_info({nombre})")]
                        tabla(("columna", "tipo SQLite"), filas)
            elif opcion in CONSULTAS:
                with closing(abrir(BASE)) as db:
                    columnas, filas = consultar(db, CONSULTAS[opcion][1])
                    tabla(columnas, filas)
                    if opcion == "7" and filas and filas[0][-2] is not None:
                        _, _, _, ventas, referencia, diferencia, _ = filas[0]
                        print(f"Ventas {ventas} − referencia {referencia} = {diferencia:+d} céntimos.")
            elif opcion == "8":
                with closing(abrir(BASE)) as db:
                    print(f"CSV exportados en {exportar(consultas(db), destino)}")
            else:
                print("Selecciona una opción de 1 a 9.")
        except (ValueError, OSError, csv.Error, sqlite3.Error) as error:
            print(f"Operación no completada. {error}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    os.umask(0o077)
    destino = RAIZ / "exportaciones"
    try:
        menu(destino)
    except (EOFError, KeyboardInterrupt):
        print("\nSesión finalizada.")


if __name__ == "__main__":
    main()
