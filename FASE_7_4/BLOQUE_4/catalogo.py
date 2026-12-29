"""Extensión de solo lectura del laboratorio. Dos destinos de Macro Deck."""
from pathlib import Path
import json
import os
import subprocess
import sys
import time

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import abrir_laboratorio as acceso

web = acceso.lab
motor = web.lab
web.PUERTO = 17435
web.HOST = f"127.0.0.1:{web.PUERTO}"
web.ORIGEN = "http://" + web.HOST
acceso.MARCA = b"BI74-CATALOGO-DUCKDB-1"
VISTAS = ("tablas", "guardadas")
FORMATOS = ("csv", "parquet")
TABLAS = ("ventas", "clientes", "referencia_kpi")
FICHERO = BASE / "favoritas.json"


def inspeccionar(formato):
    motor.exigir(formato in FORMATOS and Path(sys.prefix).resolve() == motor.DOS/".venv", "Entorno inválido")
    motor.acotar()
    motor.referencias("duckdb")
    sys.path.insert(0, str(motor.DOS))
    import motor_duckdb as adaptador

    with adaptador.conexion() as db:
        adaptador.registrar(db, formato)
        presentes = db.execute("SELECT table_name FROM information_schema.tables "
                               "WHERE table_catalog='temp' AND table_type='VIEW'").fetchall()
        motor.exigir(sorted(n for n, in presentes) == sorted(TABLAS), "Catálogo inesperado")
        ventas = adaptador.perfil(db)
        tablas = {"ventas": {"columnas": ventas.pop("esquema"), "filas": ventas.pop("filas")}}
        for nombre in TABLAS[1:]:
            # Solo constantes del programa. Los nombres nunca proceden del navegador.
            columnas = db.execute("DESCRIBE " + nombre).fetchall()
            filas = db.execute("SELECT count(*) FROM " + nombre).fetchone()[0]
            tablas[nombre] = {"columnas": {c[0]:c[1] for c in columnas}, "filas": filas}
        return {"formato": formato, "tablas": tablas, "controles": ventas}


def perfil(formato):
    motor.exigir(formato in FORMATOS and motor.memoria() >= motor.RAM_MIN, "Origen o RAM")
    r = subprocess.run([str(motor.PYTHON_DUCK), "-I", "-B", "-X", "utf8", str(BASE/"catalogo.py"),
                        "--perfil", formato], stdin=subprocess.DEVNULL, capture_output=True,
                       cwd=BASE, timeout=motor.SEGUNDOS)
    motor.exigir(r.returncode == 0 and len(r.stdout) <= motor.MAX_BYTES, "Perfil no válido")
    datos = json.loads(r.stdout)
    motor.exigir(datos["formato"] == formato and tuple(datos["tablas"])==TABLAS, "Lote incorrecto")
    return datos


def favoritas():
    if not FICHERO.exists():
        return {}
    motor.exigir(FICHERO.resolve(strict=True)==FICHERO and FICHERO.stat().st_size<=512, "Destino inválido")
    prefs = json.loads(FICHERO.read_bytes())
    motor.exigir(type(prefs) is dict and all(k in motor.CONSULTAS and v in FORMATOS for k,v in prefs.items()),
                 "Preferencias inválidas")
    return prefs


def cambiar(nombre, formato):
    motor.exigir(nombre in motor.CONSULTAS and formato in (*FORMATOS, "quitar"), "Selección inválida")
    prefs = favoritas()
    if formato == "quitar":
        prefs.pop(nombre, None)
    else:
        prefs[nombre] = formato
    # El servidor procesa una sola petición a la vez. Sustitución atómica en el mismo directorio.
    temporal = FICHERO.with_suffix(".nuevo")
    with temporal.open("x", encoding="ascii") as f:
        json.dump(prefs, f, sort_keys=True)
    temporal.replace(FICHERO)
    return prefs


class Peticion(web.Peticion):
    def do_POST(self):
        if not self.path.startswith(("/perfil/", "/favoritas")):
            return super().do_POST()
        if (not self.local() or self.headers.get_all("Origin") != [web.ORIGEN]
                or self.headers.get_all("X-BI-Lab") != ["3"]):
            return self.responder(403)
        partes = self.path.split("/")
        try:
            if self.path == "/favoritas":
                datos = favoritas()
            elif len(partes)==4 and partes[1]=="favoritas" and partes[2] in motor.CONSULTAS and partes[3] in (*FORMATOS,"quitar"):
                datos = cambiar(partes[2], partes[3])
            elif self.path in {"/perfil/"+fmt for fmt in FORMATOS}:
                datos = perfil(partes[2])
            else:
                return self.responder(404)
            self.responder(200, json.dumps(datos).encode(), "application/json")
        except subprocess.TimeoutExpired:
            self.responder(504)
        except (ValueError, RuntimeError, OSError, MemoryError):
            self.responder(503, b"No se pudo validar la solicitud.")


def preparar(s):
    s.RequestHandlerClass = Peticion
    s.recursos["/laboratorio-bi"] = (acceso.MARCA, "text/plain")
    html, tipo = s.recursos["/"]
    punto = b'<form id="controles">'
    motor.exigir(html.count(punto)==1, "Interfaz de origen incompatible")
    zona = b'<section id="catalogo" aria-label="DuckDB"></section>'
    for vista in VISTAS:
        s.recursos["/"+vista] = (html.replace(punto, zona+punto), tipo)
    for nombre in ("panel.js","estilos.css"):
        recurso, mime = s.recursos["/"+nombre]
        extra = (BASE/("catalogo"+Path(nombre).suffix)).read_bytes()
        s.recursos["/"+nombre] = (recurso+b"\n"+extra, mime)


def abrir(vista):
    motor.exigir(vista in VISTAS, "Acceso fuera de catálogo")
    destino = web.ORIGEN + "/" + vista
    if acceso.activo():
        os.startfile(destino)
        return
    motor.referencias("duckdb")
    with web.Laboratorio() as s:
        preparar(s)
        os.startfile(destino)
        fin = time.monotonic() + 3600
        while time.monotonic() < fin:
            s.handle_request()


if __name__ == "__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--perfil":
        print(json.dumps(inspeccionar(sys.argv[2])))
    else:
        motor.exigir(len(sys.argv)==2, "Se requiere un destino autorizado")
        abrir(sys.argv[1])
