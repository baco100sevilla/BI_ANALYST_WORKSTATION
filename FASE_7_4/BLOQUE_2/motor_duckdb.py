"""Adaptador cerrado para los cinco informes sintéticos de 7.4. No acepta SQL libre."""

import csv
import hashlib
import json
from pathlib import Path
from time import perf_counter_ns

import duckdb


RAIZ = Path(__file__).resolve().parent
B1 = RAIZ.parent / "BLOQUE_1"
CSV = B1 / "datos/ventas_sinteticas.csv"
REF = B1 / "datos/referencia.json"
PARQUET = RAIZ / "datos/ventas_sinteticas.parquet"
BASELINE = B1 / "RESULTADOS_WINDOWS.json"
HUELLA_BASE = "5ed134535f504573bbd96b2a20732965d3fb66a237981f7502c8af587036ac6f"
CONSULTAS = ("total_ventas", "ventas_por_periodo", "nulos", "huerfanas", "conciliacion")
TIPOS = {"venta_id": "VARCHAR", "fecha": "VARCHAR", "cliente_id": "VARCHAR",
         "importe_centimos": "BIGINT"}
CONFIG = {
    "threads": 1, "memory_limit": "256MiB", "temp_directory": "",
    "autoload_known_extensions": False, "autoinstall_known_extensions": False,
    "allow_unsigned_extensions": False, "allow_community_extensions": False,
    "allow_persistent_secrets": False, "lock_configuration": True,
}


def exigir(condicion, mensaje):
    if not condicion:
        raise ValueError(mensaje)


def sha(ruta):
    exigir(ruta.resolve(strict=True) == ruta and not ruta.is_symlink() and ruta.is_file(),
           f"Origen sustituido o no permitido: {ruta.name}")
    with ruta.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def referencia():
    exigir(sha(BASELINE) == HUELLA_BASE, "El informe original del bloque 1 ha cambiado")
    base = json.loads(BASELINE.read_bytes())
    exigir(base["veredicto"] == "APTO" and base["csv_identicos_entre_pasadas"], "Base sin certificar")
    for nombre, huella in base["fuentes_sha256"].items():
        exigir(sha(B1 / nombre) == huella, f"Original alterado: {nombre}")
    return base


def conexion():
    exigir(duckdb.__version__ == "2.0.1", "Versión de DuckDB distinta de la validada")
    return duckdb.connect(":memory:", config=CONFIG)


def leer_csv(db):
    with CSV.open(encoding="utf-8-sig", newline="") as fichero:
        exigir(next(csv.reader(fichero)) == list(TIPOS), "Cabecera CSV inesperada")
    return db.read_csv(str(CSV), header=True, auto_detect=False, columns=TIPOS)


def preparar():
    """Única publicación permitida. La creación exclusiva evita sobrescribir una copia."""
    referencia()
    PARQUET.parent.mkdir(exist_ok=True)
    exigir(PARQUET.parent.resolve() == PARQUET.parent and not PARQUET.is_symlink(),
           "Destino fuera de la carpeta de ensayo")
    exigir(not PARQUET.exists(), "El Parquet ya existe. Usa la validación de solo lectura.")
    with conexion() as db:
        inicio = perf_counter_ns()
        leer_csv(db).write_parquet(str(PARQUET), compression="uncompressed", overwrite=False)
        return round((perf_counter_ns() - inicio) / 1e6, 3)


def registrar(db, formato):
    # Las vistas se registran en temp y solo duran lo que dura esta conexión.
    ref = json.loads(REF.read_bytes())
    if formato == "csv":
        ventas = leer_csv(db)
    elif formato == "parquet":
        ventas = db.read_parquet(str(PARQUET))
    else:
        raise ValueError("Solo se admiten csv y parquet")
    exigir(dict(zip(ventas.columns, map(str, ventas.types), strict=True)) == TIPOS,
           "Tipos no comparables")
    db.register("ventas", ventas)
    db.register("clientes", db.sql("SELECT unnest(?::VARCHAR[]) AS cliente_id",
                                   params=[ref["clientes"]]))
    db.register("referencia_kpi", db.sql(
        "SELECT ?::VARCHAR AS periodo, ?::BIGINT AS ventas_centimos",
        params=[ref["periodo"], ref["ventas_centimos"]]))


def perfil(db):
    columnas = db.execute("DESCRIBE ventas").fetchall()
    filas, claves, filas_distintas, invalidas = db.execute("""
        SELECT count(*), count(DISTINCT venta_id), count(DISTINCT (venta_id, fecha, cliente_id, importe_centimos)),
               count(*) FILTER (WHERE try_cast(fecha AS DATE) IS NULL
                     OR strftime(try_cast(fecha AS DATE), '%Y-%m-%d') <> fecha)
        FROM ventas
    """).fetchone()
    exigir(filas == 10000 and filas == claves == filas_distintas and invalidas == 0,
           "Volumen, unicidad o formato de fecha no válidos")
    return {"esquema": {f[0]: f[1] for f in columnas}, "filas": filas,
            "duplicados_venta_id": filas - claves, "duplicados_fila_completa": filas - filas_distintas,
            "fechas_invalidas": invalidas}


def ejecutar(formato):
    """Devuelve agregados de la lista permitida. Los datos no se materializan en una base."""
    base = referencia()
    sql = {n: (B1 / "sql" / (n + ".sql")).read_text(encoding="utf-8") for n in CONSULTAS}
    with conexion() as db:
        inicio = perf_counter_ns()
        registrar(db, formato)
        vistas = db.execute("""
            SELECT table_name FROM information_schema.tables
            WHERE table_catalog='temp' AND table_type='VIEW' ORDER BY table_name
        """).fetchall()
        exigir(vistas == [("clientes",), ("referencia_kpi",), ("ventas",)], "Vistas inesperadas")
        inicio_perfil = perf_counter_ns()
        resumen = perfil(db)
        inicio_sql = perf_counter_ns()
        resultados, tiempos = {}, {}
        for nombre, sentencia in sql.items():
            t = perf_counter_ns()
            cursor = db.execute(sentencia)
            filas = cursor.fetchall()
            tiempos[nombre] = round((perf_counter_ns() - t) / 1e6, 3)
            columnas = [c[0] for c in cursor.description]
            tabla = {"columnas": columnas, "filas": [list(f) for f in filas]}
            esperado = base["consultas_conciliadas"][nombre]
            exigir(tabla["columnas"] == esperado["columnas"] and tabla["filas"] == esperado["filas"],
                   f"Discrepancia con bloque 1: {nombre}")
            resultados[nombre] = tabla
        fin = perf_counter_ns()
        # Se coteja el contenido íntegro, no solo el total. La ordenación se limita al cotejo.
        cursor = db.execute("SELECT venta_id, fecha, cliente_id, importe_centimos FROM ventas ORDER BY venta_id")
        h = hashlib.sha256()
        for fila in cursor.fetchall():
            h.update(json.dumps(fila, separators=(",", ":"), ensure_ascii=True).encode() + b"\n")
        resumen["sha256_filas_ordenadas"] = h.hexdigest()
        resumen["nulos"] = dict(resultados["nulos"]["filas"])
    return {"perfil": resumen, "resultados": resultados,
            "vistas_ms": round((inicio_perfil - inicio) / 1e6, 3),
            "perfil_ms": round((inicio_sql - inicio_perfil) / 1e6, 3),
            "cinco_sql_ms": round((fin - inicio_sql) / 1e6, 3), "tiempo_sql_ms": tiempos}
