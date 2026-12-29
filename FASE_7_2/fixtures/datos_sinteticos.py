"""Históricos ficticios con la forma de SQLite de fase 7.1."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
import sys

FASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FASE / "src"))
from dashboard import instantanea, publicar, renderizar
from dominio import utc
from repositorio import Repositorio, conexion, transaccion

CORTE = "2026-12-21T17:00:00.000Z"
BASE = datetime(2026, 12, 21, 16, 59, tzinfo=timezone.utc)
DISPOSITIVOS = ("windows-demo", "android-demo")


def f_uuid(texto):
    return str(uuid5(NAMESPACE_URL, "etl-control-demo-v1:" + texto))


def datos_demo(carpeta, total, dispositivo_etiqueta="windows-demo", *, desplazamiento=0, abiertas=0):
    repo = Repositorio(carpeta)
    repo.inicializar()
    id_dispositivo = f_uuid(dispositivo_etiqueta)
    filas, controles, metricas, incidencias = [], [], [], []
    estados = ["correcto"] * 12 + ["advertencia"] * 4 + ["fallido"] * 2 + ["interrumpido"]
    for i in range(total):
        j = i + desplazamiento
        ejecucion = f_uuid(f"{dispositivo_etiqueta}:run:{j}")
        clave = f_uuid(f"{dispositivo_etiqueta}:lote:{j}")
        fecha = utc(BASE - timedelta(days=i % 7, minutes=(i // 7) % 700))
        estado = ("pendiente" if i % 2 == 0 else "en_ejecucion") if i < abiertas else estados[j % len(estados)]
        fin = fecha if estado in ("correcto", "advertencia", "fallido") else None
        resuelto = fecha if fin or estado == "interrumpido" else None
        inicio = fecha if estado != "pendiente" else None
        mide = estado in ("correcto", "advertencia")
        secure = j % 3 != 1
        conteo = 650 + (j % 29) * 123 if mide else None
        rechazos = j % 4 + 1 if mide and estado == "advertencia" and secure else 0
        leidos = conteo
        aceptadas = conteo - rechazos if mide and secure else None
        conocidas = resuelto is not None
        incidente = (
            ("C01", "bloqueante") if estado == "fallido" else
            ("hallazgo_etl", "bloqueante") if estado == "interrumpido" else
            ("nulos_csv", "advertencia") if estado == "advertencia" else None
        )
        num_c = (7 if secure else 3) if mide else (1 if estado == "fallido" else None)
        superados = num_c if mide and estado == "correcto" else num_c - 1 if num_c is not None else None
        fallidos = num_c - superados if num_c is not None else None
        filas.append((ejecucion, f_uuid("sol:" + ejecucion), id_dispositivo,
                      "secure_staging" if secure else "csv_calidad", "D1-1" if secure else "2.2",
                      "secure_etl_sintetico" if secure else "csv_local",
                      "staging" if secure else "diagnostico", "1", clave, 1, estado, fecha, inicio, fin,
                      resuelto, inicio, (850 + j % 50 * 90) if fin else None, leidos, aceptadas,
                      rechazos if aceptadas is not None else None, 0 if aceptadas is not None else None,
                      int(bool(incidente)) if conocidas else None, superados, fallidos))
        if incidente:
            incidencias.append((ejecucion, incidente[0], "entrada", incidente[1], 1))
        if mide:
            nombres = ["C01", "C02", "C03", "C04", "C05", "C06", "C07"] if secure else [
                "estructura_csv", "nulos_csv", "duplicados_csv"]
            controles.extend((ejecucion, c, "entrada", "1", "superado" if k < superados else "fallido",
                              "advertencia") for k, c in enumerate(nombres))
            if secure:
                metricas.extend((
                    (ejecucion, "conciliacion_diferencia", "entrada", "1", "lote_actual", "filas", 0, None, "medida"),
                    (ejecucion, "antiguedad", "entrada", "1", "lote_actual", "s", 12000 + j * 90, None, "medida"),
                    (ejecucion, "filas_rechazadas", "entrada", "1", "lote_actual", "filas", rechazos, conteo, "medida"),
                ))
            else:
                metricas.extend((
                    (ejecucion, "nulos", "entrada", "1", "lote_actual", "celdas", j % 4, conteo, "medida"),
                    (ejecucion, "excedentes_duplicados", "entrada", "1", "lote_actual", "filas",
                     j % 2, conteo, "medida"),
                    (ejecucion, "filas_mal_formadas", "entrada", "1", "lote_actual", "filas", 0, conteo, "medida"),
                ))
    with conexion(repo.base, escritura=True) as db, transaccion(db, escritura=True):
        db.execute("UPDATE dispositivo SET id = ? WHERE singleton = 1", (id_dispositivo,))
        db.executemany(
            """INSERT INTO ejecuciones(id,solicitud_id,dispositivo_id,proceso_id,proceso_version,origen_ref,etapa,
            politica_version,lote_id,intento,estado,registrado_utc,inicio_utc,fin_utc,resuelto_utc,ultima_actividad_utc,
            duracion_ms,leidos,aceptados,rechazados,omitidos,incidencia_total,controles_superados,controles_fallidos)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", filas,
        )
        db.executemany("INSERT INTO controles VALUES(?,?,?,?,?,?)", controles)
        db.executemany("INSERT INTO metricas VALUES(?,?,?,?,?,?,?,?,?)", metricas)
        db.executemany("INSERT INTO incidencias VALUES(?,?,?,?,?)", incidencias)
    return repo


def demo_visual(raiz):
    primero = datos_demo(raiz / "demo-uno", 12, abiertas=1)
    segundo = datos_demo(raiz / "demo-dos", 9, DISPOSITIVOS[1], desplazamiento=12, abiertas=2)
    inicial = instantanea(primero.raiz, "demo", sintetica=True)
    otro = instantanea(segundo.raiz, "demo", sintetica=True)
    inicial["reportes"].extend(otro["reportes"])
    inicial["abiertas"].extend(otro["abiertas"])
    inicial.update(capturado_utc=CORTE, alias_dispositivo={
        f_uuid(DISPOSITIVOS[0]): "Windows (demo)", f_uuid(DISPOSITIVOS[1]): "Android (demo)",
    })
    for reporte in inicial["reportes"]:
        reporte.update(generado_utc=CORTE, informe_id=f_uuid("informe:" + reporte["dispositivo_id"]))
    return inicial


if __name__ == "__main__":
    from tempfile import TemporaryDirectory

    with TemporaryDirectory(prefix="etl72-demo-") as carpeta:
        publicar(renderizar(demo_visual(Path(carpeta))), FASE / "ETL_CONTROL_CENTER.html")
