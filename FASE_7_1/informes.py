"""Proyección JSON local por intervalo de resolución."""

from collections import Counter
import json

from dominio import TERMINALES, exigir, fecha_utc, proyectar_metrica, utc, uuid_id
from repositorio import VERSION
from sistema import temporal


CAMPOS_EJECUCION = (
    "proceso_id", "proceso_version", "politica_version", "origen_ref", "etapa", "lote_id",
    "intento", "reejecucion_de", "estado", "inicio_utc", "fin_utc", "resuelto_utc",
    "ultima_actividad_utc", "duracion_ms", "serie_id", "ventana_inicio_utc", "ventana_fin_utc",
)


def proyectar(db, fila):
    identificador = fila["id"]
    resultados = Counter(
        c[0] for c in db.execute("SELECT resultado FROM controles WHERE ejecucion_id = ?", (identificador,))
    )
    incidencias = db.execute(
        """SELECT regla_id, ambito_id, gravedad, cantidad FROM incidencias
           WHERE ejecucion_id = ? ORDER BY regla_id, ambito_id, gravedad""", (identificador,),
    )
    metricas = db.execute(
        """SELECT metrica_id, ambito_id, unidad, valor, denominador, calidad_medicion,
                  formula_version, ventana_id FROM metricas
           WHERE ejecucion_id = ? ORDER BY metrica_id, ambito_id, ventana_id""", (identificador,),
    )
    return {
        "ejecucion_id": identificador,
        **{campo: fila[campo] for campo in CAMPOS_EJECUCION},
        "registros": {k: fila[k] for k in ("leidos", "aceptados", "rechazados", "omitidos")},
        "controles": {"superados": fila["controles_superados"], "fallidos": fila["controles_fallidos"],
                      "no_evaluados": resultados["no_evaluado"] if resultados else None,
                      "no_aplica": resultados["no_aplica"] if resultados else None},
        "incidencia_total": fila["incidencia_total"],
        "incidencias": [dict(i) for i in incidencias],
        "metricas": [proyectar_metrica(m) for m in metricas],
    }


def informe(repo, desde, hasta):
    exigir(fecha_utc(desde) < fecha_utc(hasta), "ventana_invalida")
    with repo.lectura_informe(desde, hasta) as (db, dispositivo, filas):
        intentos = Counter(fila["estado"] for fila in filas)
        return {
            "schema_version": VERSION,
            "informe_id": uuid_id(),
            "dispositivo_id": dispositivo,
            "generado_utc": utc(),
            "ventana": {"desde_utc": desde, "hasta_utc": hasta, "referencia": "resuelto_utc"},
            "intentos_por_estado": {estado: intentos[estado] for estado in TERMINALES},
            "ejecuciones": [proyectar(db, fila) for fila in filas],
        }


def exportar(repo, desde, hasta):
    contenido = informe(repo, desde, hasta)
    destino = repo.raiz / f"informe-{contenido['informe_id']}.json"
    with repo.propietario(), temporal(destino) as local, local.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(contenido, f, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2)
        f.write("\n")
    return destino.name
