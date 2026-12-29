"""Servidor efímero de bucle local para el laboratorio. Solo publica tres recursos fijos."""
from collections import OrderedDict
from datetime import datetime
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import secrets
import subprocess
import sys
import time

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))
import laboratorio as lab

PUERTO = 17433
HOST = f"127.0.0.1:{PUERTO}"
ORIGEN = "http://" + HOST
CSV = RAIZ / "evidencias/CSV"
VISTAS = {"/": ("index.html", "text/html"), "/estilos.css": ("estilos.css", "text/css"),
          "/panel.js": ("panel.js", "text/javascript")}
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
       "img-src data:; form-action 'none'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")


def conservar(nombre, contenido):
    lab.exigir(nombre in lab.CONSULTAS and CSV.resolve(strict=True) == CSV, "Destino inválido")
    destino = CSV / (nombre + ".csv")
    if destino.exists():
        lab.comprobar_archivo(destino, hashlib.sha256(contenido).hexdigest())
    else:
        with destino.open("xb") as f:
            f.write(contenido)
    return destino


class Laboratorio(HTTPServer):
    allow_reuse_address = False

    def __init__(self, ensayo=False):
        self.ensayo = ensayo
        self.lotes = OrderedDict()
        self.registro = []
        self.timeout = 1
        self.recursos = {}
        for url, (archivo, mime) in VISTAS.items():
            ruta = RAIZ / "web" / archivo
            lab.exigir(ruta.resolve(strict=True) == ruta, "Recurso fuera del laboratorio")
            self.recursos[url] = (ruta.read_bytes(), mime + "; charset=utf-8")
        super().__init__(("127.0.0.1", PUERTO), Peticion)

    def get_request(self):
        sock, cliente = super().get_request()
        sock.settimeout(4)
        return sock, cliente

    def registrar(self, accion, opcion, **extra):
        if self.ensayo:
            self.registro.append({"hora": datetime.now().astimezone().isoformat(timespec="milliseconds"),
                                  "accion": accion, "opcion": opcion, **extra})


class Peticion(BaseHTTPRequestHandler):
    server_version = "BI74"
    sys_version = ""

    def log_message(self, *_):
        pass

    def responder(self, estado, contenido=b"", mime="text/plain; charset=utf-8", descarga=None):
        self.send_response(estado)
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(contenido)))
        if descarga:
            self.send_header("Content-Disposition", f'attachment; filename="BI74B3-{descarga}.csv"')
        self.end_headers()
        self.wfile.write(contenido)

    def local(self):
        return (self.client_address[0] == "127.0.0.1" and self.headers.get_all("Host") == [HOST]
                and not self.headers.get_all("Transfer-Encoding")
                and self.headers.get_all("Content-Length", ["0"]) == ["0"])

    def do_GET(self):
        if not self.local():
            return self.responder(403)
        if self.path not in self.server.recursos:
            return self.responder(404)
        contenido, tipo = self.server.recursos[self.path]
        self.responder(200, contenido, tipo)

    def do_POST(self):
        if not self.local() or self.headers.get_all("Origin") != [ORIGEN] or self.headers.get_all("X-BI-Lab") != ["3"]:
            return self.responder(403)
        try:
            if self.path in {"/ejecutar/" + op for op in lab.OPCIONES}:
                opcion = self.path.rsplit("/", 1)[1]
                antes = time.perf_counter()
                datos = lab.ejecutar(opcion)
                datos["duracion"] = round((time.perf_counter() - antes) * 1000)
                clave = secrets.token_hex(16)
                self.server.lotes[clave] = (time.monotonic(), opcion, datos["tablas"])
                if len(self.server.lotes) > 4:
                    self.server.lotes.popitem(last=False)
                self.server.registrar("ejecutar", opcion, ms=datos["duracion"], pico_mib=datos["pico_mib"],
                                      huella=hashlib.sha256(json.dumps(datos["tablas"], sort_keys=True).encode()).hexdigest())
                return self.responder(200, json.dumps(dict(datos, lote=clave)).encode(), "application/json")
            if self.path == "/guardar" or self.path in {"/csv/" + n for n in lab.CONSULTAS}:
                lote = self.server.lotes.get(self.headers.get("X-BI-Lote"))
                if not lote or time.monotonic() - lote[0] > 900:
                    return self.responder(409, b"Ejecuta de nuevo para exportar.")
                if self.path == "/guardar":
                    ficheros = {n: lab.csv_resultado(n, lote[2]) for n in lab.CONSULTAS}
                    for n, contenido in ficheros.items():
                        conservar(n, contenido)
                    self.server.registrar("guardar", lote[1], cantidad=len(ficheros))
                    return self.responder(204)
                nombre = self.path.rsplit("/", 1)[1]
                datos = lab.csv_resultado(nombre, lote[2])
                self.server.registrar("csv", lote[1], archivo=nombre, bytes=len(datos),
                                      sha256=hashlib.sha256(datos).hexdigest())
                return self.responder(200, datos, "text/csv; charset=utf-8", nombre)
            self.responder(404)
        except subprocess.TimeoutExpired:
            self.responder(504, b"Tiempo agotado. El proceso se ha detenido.")
        except (ValueError, RuntimeError, OSError, MemoryError):
            self.responder(503, b"No se pudo validar el lote. Comprueba las huellas, el motor y la RAM disponible.")


def servir(ensayo=False):
    lab.referencias("sqlite")
    # Una sesión y una ejecución a la vez. Sin puertos LAN ni entrada de rutas por HTTP.
    with Laboratorio(ensayo) as s:
        print(f"BI Analyst Workstation | {ORIGEN}/ | Ctrl+C para terminar", flush=True)
        fin = time.monotonic() + (1800 if ensayo else 3600)
        try:
            while time.monotonic() < fin:
                s.handle_request()
        except KeyboardInterrupt:
            pass
        finally:
            if ensayo:
                salida = RAIZ / "evidencias" / f"sesion-{time.time_ns()}.json"
                with salida.open("x", encoding="utf-8") as f:
                    json.dump(s.registro, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    lab.exigir(sys.flags.isolated and sys.flags.dont_write_bytecode, "Usa -I -B")
    lab.exigir(sys.argv[1:] in ([], ["--ensayo"]), "Opción desconocida")
    servir(bool(sys.argv[1:]))
