"""Historial local. Las publicaciones y transacciones carecen de datos de origen."""

from contextlib import contextmanager, closing
from dataclasses import asdict
from pathlib import Path
import sqlite3
import sys
import time

from dominio import ErrorMonitor, TERMINALES, exigir, fecha_utc, milisegundos, utc, uuid_id
from sistema import bloqueo, carpeta_operativa, ruta_local, temporal


ESQUEMA = Path(__file__).with_name("esquema.sql")
APP_ID = 0x45544C37
VERSION = 1
NOMBRE_BASE = "monitor.sqlite3"
NOMBRE_BLOQUEO = "monitor.lock"
MAX_INFORME = 1000


@contextmanager
def conexion(ruta, *, escritura=False, nueva=False):
    exigir(sys.version_info >= (3, 12), "python_no_compatible")
    exigir(sqlite3.sqlite_version_info >= (3, 37, 0), "sqlite_no_compatible")
    ruta = ruta_local(ruta)
    for sufijo in ("-journal", "-wal", "-shm"):
        ruta_local(ruta.with_name(ruta.name + sufijo))
    modo = "rw" if escritura else "ro"
    with closing(sqlite3.connect(f"{ruta.as_uri()}?mode={modo}", uri=True,
                                 isolation_level=None, timeout=3)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA trusted_schema = OFF")
        if not nueva:
            exigir(
                (db.execute("PRAGMA application_id").fetchone()[0],
                 db.execute("PRAGMA user_version").fetchone()[0]) == (APP_ID, VERSION),
                "base_no_compatible",
            )
        if escritura:
            exigir(db.execute("PRAGMA journal_mode").fetchone()[0].lower() == "delete",
                   "diario_no_admitido")
            db.execute("PRAGMA synchronous = FULL")
        yield db


@contextmanager
def transaccion(db, escritura=False):
    db.execute("BEGIN IMMEDIATE" if escritura else "BEGIN")
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise


def dispositivo(db):
    fila = db.execute("SELECT id FROM dispositivo WHERE singleton = 1").fetchone()
    exigir(fila is not None, "base_no_compatible")
    return uuid_id(fila["id"])


def comprobar(db):
    integridad = [fila[0] for fila in db.execute("PRAGMA integrity_check")]
    referencias = db.execute("PRAGMA foreign_key_check").fetchmany(1)
    exigir(integridad == ["ok"] and not referencias, "integridad_sqlite")
    return {"dispositivo_id": dispositivo(db), "integrity_check": "ok",
            "foreign_key_check": 0, "schema_version": VERSION}


def evento(db, ejecucion, secuencia, instante, estado, motivo):
    db.execute(
        "INSERT INTO eventos VALUES (?, ?, ?, ?, ?)", (ejecucion, secuencia, instante, estado, motivo)
    )


def obtener(db, ejecucion):
    fila = db.execute("SELECT * FROM ejecuciones WHERE id = ?", (ejecucion,)).fetchone()
    exigir(fila is not None, "ejecucion_no_encontrada")
    return fila


class Repositorio:
    def __init__(self, raiz):
        self.raiz = carpeta_operativa(raiz)
        self.base = self.raiz / NOMBRE_BASE

    def propietario(self):
        return bloqueo(self.raiz / NOMBRE_BLOQUEO)

    def inicializar(self):
        self.raiz.mkdir(exist_ok=True)
        with self.propietario():
            if self.base.exists():
                with conexion(self.base) as db:
                    return dispositivo(db)
            self.exigir_directorio_vacio()
            identificador = uuid_id()
            with temporal(self.base) as local, conexion(local, escritura=True, nueva=True) as db:
                # executescript empieza con BEGIN y no contiene COMMIT.
                db.executescript("BEGIN IMMEDIATE;\n" + ESQUEMA.read_text(encoding="utf-8"))
                db.execute(f"PRAGMA application_id = {APP_ID}")
                db.execute(f"PRAGMA user_version = {VERSION}")
                db.execute("INSERT INTO dispositivo VALUES (1, ?, ?)", (identificador, utc()))
                comprobar(db)
                db.commit()
            return identificador

    def exigir_directorio_vacio(self):
        exigir(
            all(hijo.name == NOMBRE_BLOQUEO for hijo in self.raiz.iterdir()),
            "directorio_operativo_no_vacio",
        )

    def registrar(self, solicitud):
        datos = solicitud.datos()
        with conexion(self.base, escritura=True) as db, transaccion(db, escritura=True):
            repetida = db.execute(
                "SELECT * FROM ejecuciones WHERE solicitud_id = ?", (solicitud.solicitud_id,)
            ).fetchone()
            if repetida is not None:
                exigir(all(repetida[campo] == valor for campo, valor in datos.items()),
                       "solicitud_en_conflicto")
                return dict(repetida)
            ultimo = db.execute(
                """SELECT * FROM ejecuciones WHERE proceso_id = ? AND etapa = ? AND lote_id = ?
                   ORDER BY intento DESC LIMIT 1""",
                (datos["proceso_id"], datos["etapa"], solicitud.lote_id),
            ).fetchone()
            if ultimo is None:
                exigir(solicitud.reejecucion_de is None, "reejecucion_invalida")
                intento = 1
            else:
                exigir(solicitud.reejecucion_de == ultimo["id"] and ultimo["estado"] in TERMINALES,
                       "reejecucion_invalida")
                exigir(
                    all(ultimo[campo] == datos[campo]
                        for campo in ("origen_ref", "serie_id", "ventana_inicio_utc", "ventana_fin_utc")),
                    "reejecucion_invalida",
                )
                intento = ultimo["intento"] + 1
            datos.update(id=uuid_id(), dispositivo_id=dispositivo(db), intento=intento,
                         estado="pendiente", registrado_utc=utc())
            nombres = ", ".join(datos)
            parametros = ", ".join(f":{campo}" for campo in datos)
            db.execute(f"INSERT INTO ejecuciones ({nombres}) VALUES ({parametros})", datos)
            evento(db, datos["id"], 1, datos["registrado_utc"], "pendiente", "registro")
            return dict(obtener(db, datos["id"]))

    def estado(self, ejecucion):
        with conexion(self.base) as db:
            return dict(obtener(db, uuid_id(ejecucion)))

    def iniciar(self, ejecucion, instante):
        with conexion(self.base, escritura=True) as db, transaccion(db, escritura=True):
            actual = db.execute(
                """UPDATE ejecuciones SET estado = 'en_ejecucion', inicio_utc = ?, ultima_actividad_utc = ?
                   WHERE id = ? AND estado = 'pendiente'""",
                (instante, instante, ejecucion),
            )
            exigir(actual.rowcount == 1, "transicion_invalida")
            evento(db, ejecucion, 2, instante, "en_ejecucion", "inicio_observado")

    def recuperar_huerfana(self, cuando):
        with conexion(self.base, escritura=True) as db, transaccion(db, escritura=True):
            fila = db.execute("SELECT * FROM ejecuciones WHERE estado = 'en_ejecucion'").fetchone()
            if fila is None:
                return None
            db.execute(
                "UPDATE ejecuciones SET estado = 'interrumpido', resuelto_utc = ? WHERE id = ?",
                (cuando, fila["id"]),
            )
            evento(db, fila["id"], 3, cuando, "interrumpido", "propietario_ausente")
            return fila["id"]

    def cerrar(self, ejecucion, observacion, fin, duracion):
        estado = observacion.estado
        with conexion(self.base, escritura=True) as db, transaccion(db, escritura=True):
            actual = db.execute(
                """UPDATE ejecuciones SET estado = ?, fin_utc = ?, resuelto_utc = ?,
                   ultima_actividad_utc = ?, duracion_ms = ?, leidos = ?, aceptados = ?,
                   rechazados = ?, omitidos = ?, incidencia_total = ?,
                   controles_superados = ?, controles_fallidos = ?
                   WHERE id = ? AND estado = 'en_ejecucion'""",
                (estado, fin, fin, fin, duracion, observacion.leidos, observacion.aceptados,
                 observacion.rechazados, observacion.omitidos, *observacion.totales(), ejecucion),
            )
            exigir(actual.rowcount == 1, "transicion_invalida")
            for tabla, objetos in (
                ("controles", observacion.controles),
                ("metricas", observacion.metricas),
                ("incidencias", observacion.incidencias),
            ):
                if objetos:
                    campos = tuple(asdict(objetos[0]))
                    columnas = ", ".join(campos)
                    enlaces = ", ".join(f":{campo}" for campo in campos)
                    db.executemany(
                        f"INSERT INTO {tabla} (ejecucion_id, {columnas}) VALUES (:id, {enlaces})",
                        ({"id": ejecucion, **asdict(objeto)} for objeto in objetos),
                    )
            evento(db, ejecucion, 3, fin, estado, "cierre_observado")
            return dict(obtener(db, ejecucion))

    def linea_base(self, actual):
        if actual["serie_id"] is None:
            return None
        with conexion(self.base) as db:
            filas = db.execute(
                """SELECT ventana_inicio_utc, leidos FROM ejecuciones
                   WHERE dispositivo_id = :dispositivo_id AND proceso_id = :proceso_id
                     AND origen_ref = :origen_ref AND etapa = :etapa AND proceso_version = :proceso_version
                     AND politica_version = :politica_version AND serie_id = :serie_id
                     AND ventana_ms = :ventana_ms
                     AND ventana_fin_utc <= :ventana_inicio_utc AND lote_id <> :lote_id
                     AND estado = 'correcto' AND leidos IS NOT NULL
                   ORDER BY ventana_fin_utc DESC, intento DESC, id""", actual
            )
            inicio = fecha_utc(actual["ventana_inicio_utc"])
            for fila in filas:
                separacion = milisegundos(inicio - fecha_utc(fila["ventana_inicio_utc"]))
                if separacion % actual["ventana_ms"] == 0:
                    return fila["leidos"]
        return None

    def verificar(self):
        with conexion(self.base) as db, transaccion(db):
            return comprobar(db)

    @contextmanager
    def lectura_informe(self, desde, hasta):
        with conexion(self.base) as db, transaccion(db):
            filas = db.execute(
                """SELECT * FROM ejecuciones
                   WHERE resuelto_utc >= ? AND resuelto_utc < ?
                   ORDER BY resuelto_utc, id LIMIT ?""",
                (desde, hasta, MAX_INFORME + 1),
            ).fetchall()
            exigir(len(filas) <= MAX_INFORME, "ventana_informe_excesiva")
            yield db, dispositivo(db), filas

    def respaldar(self):
        with self.propietario():
            destino = self.raiz / f"respaldo-{uuid_id()}.sqlite3"
            copiar(self.base, destino)
            return destino.name

    def restaurar_copia(self, origen):
        origen = ruta_local(origen)
        exigir(origen.name.startswith("respaldo-") and origen.suffix == ".sqlite3", "respaldo_invalido")
        with conexion(origen) as db:
            comprobar(db)
        self.raiz.mkdir(exist_ok=True)
        with self.propietario():
            self.exigir_directorio_vacio()
            copiar(origen, self.base)
            return self.verificar()


def copiar(origen, destino):
    limite = time.monotonic() + 10

    def progreso(_estado, _pendientes, _total):
        if time.monotonic() > limite:
            raise ErrorMonitor("respaldo_tiempo_excedido")

    with conexion(origen) as db, temporal(destino) as ruta:
        with conexion(ruta, escritura=True, nueva=True) as copia:
            db.backup(copia, pages=64, progress=progreso, sleep=0.05)
            comprobar(copia)
