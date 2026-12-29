"""Acceso local, lectura acotada, publicación y bloqueo del propietario."""

from contextlib import contextmanager
import errno
import json
import math
import os
from pathlib import Path
import stat
import tempfile

from dominio import ErrorMonitor, entero, exigir


class Ocupado(ErrorMonitor):
    def __init__(self):
        super().__init__("monitor_ocupado")


def ruta_local(ruta):
    limpia = Path(os.path.abspath(ruta))
    if os.name == "nt":
        from ctypes import windll

        exigir(
            not limpia.drive.startswith("\\\\") and windll.kernel32.GetDriveTypeW(limpia.anchor) == 3,
            "ruta_no_local",
        )
    for componente in (*reversed(limpia.parents), limpia):
        try:
            datos = componente.lstat()
        except FileNotFoundError:
            continue
        es_reparse = getattr(datos, "st_file_attributes", 0) & 0x400
        exigir(not stat.S_ISLNK(datos.st_mode) and not es_reparse, "ruta_enlazada")
    return limpia


def carpeta_operativa(ruta):
    local = ruta_local(ruta)
    evitar = {".obsidian", "onedrive", "dropbox", "syncthing"}
    exigir(
        not any(parte.casefold() in evitar or parte.casefold().startswith("onedrive - ")
                for parte in local.parts),
        "directorio_operativo_no_admitido",
    )
    return local


def firma(datos):
    return datos.st_dev, datos.st_ino, datos.st_size, datos.st_mtime_ns


@contextmanager
def fuente(ruta, extension, max_bytes):
    local = ruta_local(ruta)
    exigir(local.suffix.casefold() == extension, "entrada_invalida")
    anterior = local.stat()
    exigir(stat.S_ISREG(anterior.st_mode), "entrada_invalida")
    exigir(anterior.st_size <= max_bytes, "limite_entrada")
    with local.open("rb") as archivo:
        exigir(firma(os.fstat(archivo.fileno())) == firma(anterior), "entrada_cambiada")
        yield local, archivo
        exigir(
            firma(os.fstat(archivo.fileno())) == firma(anterior) and
            firma(ruta_local(local).stat()) == firma(anterior),
            "entrada_cambiada",
        )


@contextmanager
def bloqueo(ruta):
    """Conservar el descriptor sin herencia. Procedencia del patrón: SECURE ETL incremental."""
    local = ruta_local(ruta)
    with local.open("a+b") as archivo:
        archivo.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(archivo.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(archivo.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                raise
            raise Ocupado() from None
        yield


@contextmanager
def temporal(destino):
    """Publicar en la misma carpeta sin reemplazar un informe ni un respaldo existente."""
    destino = ruta_local(destino)
    with tempfile.NamedTemporaryFile(prefix=".etl-", dir=destino.parent, delete=False) as reserva:
        ruta = Path(reserva.name)
    try:
        yield ruta
        with ruta.open("r+b") as archivo:
            os.fsync(archivo.fileno())
        if os.name == "nt":
            ruta.rename(destino)
        else:
            os.link(ruta, destino)
    finally:
        ruta.unlink(missing_ok=True)


def json_estricto(datos):
    def pares(items):
        resultado = {}
        for campo, valor in items:
            exigir(campo not in resultado, "json_invalido")
            resultado[campo] = valor
        return resultado

    def constante(_):
        raise ErrorMonitor("json_invalido")

    def decimal(texto):
        valor = float(texto)
        exigir(math.isfinite(valor), "json_invalido")
        return valor

    try:
        return json.loads(datos.decode("utf-8"), object_pairs_hook=pares, parse_constant=constante,
                          parse_int=lambda t: entero(int(t), negativo=True), parse_float=decimal)
    except (UnicodeError, ValueError, RecursionError):
        raise ErrorMonitor("json_invalido") from None
