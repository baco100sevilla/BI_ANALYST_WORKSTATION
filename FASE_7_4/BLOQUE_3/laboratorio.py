"""Catálogo cerrado del laboratorio sintético. Se ejecuta en procesos aislados de Windows."""
import csv
from contextlib import closing
import ctypes
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import time

RAIZ = Path(__file__).resolve().parent
UNO, DOS = (RAIZ.parent / n for n in ("BLOQUE_1", "BLOQUE_2"))
CERTIFICADO = DOS / "RESULTADOS_WINDOWS.json"
HASH_CERTIFICADO = "9ad28a9086ae9205b09052e697fae2b397aa35c263117360a245eb396aa6cfbf"
CONSULTAS = ("total_ventas", "ventas_por_periodo", "nulos", "huerfanas", "conciliacion")
OPCIONES = ("duckdb-csv", "duckdb-parquet", "sqlite-csv")
MAX_BYTES = 16_384
MAX_FILAS = 20
RAM_MIN = 512
RAM_PROCESO = 384
SEGUNDOS = 15
PYTHON_DUCK = DOS / ".venv/Scripts/python.exe"


def exigir(condicion, causa):
    if not condicion:
        raise ValueError(causa)


def comprobar_archivo(ruta, previsto):
    exigir(ruta.resolve(strict=True) == ruta and ruta.is_file() and ruta.stat().st_size <= 64 * 2**20,
           "Archivo ausente o fuera del catálogo")
    with ruta.open("rb") as f:
        exigir(hashlib.file_digest(f, "sha256").hexdigest() == previsto, "Huella no acreditada")


def referencias(motor):
    comprobar_archivo(CERTIFICADO, HASH_CERTIFICADO)
    ref = json.loads(CERTIFICADO.read_bytes())
    exigir(ref["veredicto"] == "APTO" and tuple(ref["resultados"]) == CONSULTAS, "Catálogo alterado")
    for nombre, sha in ref["fuentes_sha256"].items():
        comprobar_archivo(UNO / nombre, sha)
    comprobar_archivo(UNO / "RESULTADOS_WINDOWS.json", ref["bloque_1_sha256"])
    if motor == "duckdb":
        for nombre, sha in ref["codigo_sha256"].items():
            comprobar_archivo(DOS / nombre, sha)
        comprobar_archivo(DOS / "datos/ventas_sinteticas.parquet", ref["sha256_parquet"])
    return ref


def memoria():
    class Memoria(ctypes.Structure):
        _fields_ = [("size", ctypes.c_uint32), ("load", ctypes.c_uint32), ("total", ctypes.c_uint64),
                    ("libre", ctypes.c_uint64), ("resto", ctypes.c_uint64 * 5)]

    m = Memoria()
    m.size = ctypes.sizeof(m)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
        raise ctypes.WinError()
    return m.libre // 2**20


def acotar():
    """Límite privado de un único hijo. El objeto de trabajo muere con el proceso."""
    from ctypes import wintypes as w

    class Limites(ctypes.Structure):
        _fields_ = [("tiempos", ctypes.c_int64 * 2), ("flags", w.DWORD),
                    ("min", ctypes.c_size_t), ("max", ctypes.c_size_t), ("procesos", w.DWORD),
                    ("afinidad", ctypes.c_size_t), ("prioridad", w.DWORD), ("clase", w.DWORD),
                    ("io", ctypes.c_uint64 * 6), ("ram", ctypes.c_size_t), ("otros", ctypes.c_size_t * 3)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    crear = kernel.CreateJobObjectW
    crear.argtypes = [ctypes.c_void_p, w.LPCWSTR]
    crear.restype = w.HANDLE
    fijar = kernel.SetInformationJobObject
    fijar.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
    asignar = kernel.AssignProcessToJobObject
    asignar.argtypes = [w.HANDLE, w.HANDLE]
    tarea = crear(None, None)
    limites = Limites()
    limites.flags = 0x100  # JOB_OBJECT_LIMIT_PROCESS_MEMORY
    limites.ram = RAM_PROCESO * 2**20
    if not tarea or not fijar(tarea, 9, ctypes.byref(limites), ctypes.sizeof(limites)) or not asignar(tarea, -1):
        raise ctypes.WinError(ctypes.get_last_error())


def alternativa_sqlite():
    import analitica as motor

    ref = json.loads((UNO / "datos/referencia.json").read_bytes())
    with closing(sqlite3.connect(":memory:")) as db:
        db.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
        for sql in motor.ESQUEMA:
            db.execute(sql)
        db.executemany("INSERT INTO clientes VALUES (?)", ((c,) for c in ref["clientes"]))
        db.execute("INSERT INTO referencia_kpi VALUES (?,?)", (ref["periodo"], ref["ventas_centimos"]))
        n = db.executemany("INSERT INTO ventas VALUES (?,?,?,?)", motor.ventas_csv(motor.DATOS / motor.MUESTRA)).rowcount
        exigir(n == 10_000, "Lote incompatible")
        db.commit()
        db.set_authorizer(lambda op, *_: sqlite3.SQLITE_OK if op in
                          (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION,
                           sqlite3.SQLITE_TRANSACTION) else sqlite3.SQLITE_DENY)
        return {k: {"columnas": list(cols), "filas": [list(r) for r in filas]}
                for k, (cols, filas) in motor.consultas(db).items()}


def validar(tablas, esperado):
    exigir(tablas == esperado, "Resultado distinto del certificado")
    exigir(set(tablas) == set(CONSULTAS) and sum(len(t["filas"]) for t in tablas.values()) <= MAX_FILAS,
           "Volumen fuera de límite")
    exigir(len(json.dumps(tablas).encode()) <= MAX_BYTES, "Resultado demasiado grande")


def trabajo(opcion):
    exigir(opcion in OPCIONES, "Selección no autorizada")
    acotar()
    motor, formato = opcion.split("-")
    ref = referencias(motor)
    t = time.perf_counter_ns()
    if motor == "duckdb":
        exigir(Path(sys.prefix).resolve() == DOS / ".venv", "Entorno inválido")
        sys.path.insert(0, str(DOS))
        import motor_duckdb as adaptador

        tablas = adaptador.ejecutar(formato)["resultados"]
        version = adaptador.duckdb.__version__
    else:
        sys.path.insert(0, str(UNO))
        tablas = alternativa_sqlite()
        version = sqlite3.sqlite_version
    ms = round((time.perf_counter_ns() - t) / 1e6, 2)
    validar(tablas, ref["resultados"])
    if motor == "sqlite":
        comprobar_archivo(DOS / "validar_windows.py", ref["codigo_sha256"]["validar_windows.py"])
        sys.path.insert(0, str(DOS))
    import validar_windows as recursos
    pico = recursos.pico_mib()
    return {"opcion": opcion, "version": version, "tablas": tablas, "ms": ms, "pico_mib": pico}


def ejecutar(opcion):
    exigir(opcion in OPCIONES, "Selección no permitida")
    exigir(memoria() >= RAM_MIN, "Memoria disponible insuficiente")
    exe = PYTHON_DUCK if opcion.startswith("duckdb-") else Path(sys.executable)
    r = subprocess.run([str(exe), "-I", "-B", "-X", "utf8", str(RAIZ / "laboratorio.py"), opcion],
                       cwd=RAIZ, stdin=subprocess.DEVNULL, capture_output=True, timeout=SEGUNDOS)
    if r.returncode or len(r.stdout) > MAX_BYTES:
        raise RuntimeError("Proceso no validado")
    datos = json.loads(r.stdout)
    exigir(datos["opcion"] == opcion, "Origen distinto del solicitado")
    validar(datos["tablas"], referencias(opcion.split("-")[0])["resultados"])
    return datos


def csv_resultado(nombre, tablas):
    exigir(nombre in CONSULTAS, "Consulta no disponible")
    tabla = tablas[nombre]
    buf = io.StringIO(newline="")
    writer = csv.writer(buf)
    writer.writerow(tabla["columnas"])
    writer.writerows(tabla["filas"])
    contenido = buf.getvalue().encode("utf-8-sig")
    origen = json.loads((UNO / "RESULTADOS_WINDOWS.json").read_bytes())
    exigir(len(contenido) <= MAX_BYTES and hashlib.sha256(contenido).hexdigest() ==
           origen["consultas_conciliadas"][nombre]["sha256_csv"], "Exportación distinta del patrón")
    return contenido


if __name__ == "__main__":
    exigir(sys.flags.isolated and sys.flags.dont_write_bytecode and len(sys.argv) == 2, "Usa el lanzador")
    print(json.dumps(trabajo(sys.argv[1]), ensure_ascii=False))
