CREATE TABLE dispositivo (
    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
    id TEXT NOT NULL UNIQUE,
    creado_utc TEXT NOT NULL
) STRICT;

CREATE TABLE ejecuciones (
    id TEXT PRIMARY KEY,
    solicitud_id TEXT NOT NULL UNIQUE,
    dispositivo_id TEXT NOT NULL REFERENCES dispositivo(id),
    proceso_id TEXT NOT NULL,
    proceso_version TEXT NOT NULL,
    origen_ref TEXT NOT NULL,
    etapa TEXT NOT NULL,
    politica_version TEXT NOT NULL,
    lote_id TEXT NOT NULL,
    intento INTEGER NOT NULL CHECK (intento >= 1),
    reejecucion_de TEXT REFERENCES ejecuciones(id),
    serie_id TEXT,
    ventana_inicio_utc TEXT,
    ventana_fin_utc TEXT,
    ventana_ms INTEGER CHECK (ventana_ms > 0),
    estado TEXT NOT NULL CHECK (estado IN (
        'pendiente', 'en_ejecucion', 'correcto', 'advertencia', 'fallido', 'interrumpido'
    )),
    registrado_utc TEXT NOT NULL,
    inicio_utc TEXT,
    fin_utc TEXT,
    resuelto_utc TEXT,
    ultima_actividad_utc TEXT,
    duracion_ms INTEGER CHECK (duracion_ms >= 0),
    leidos INTEGER CHECK (leidos >= 0),
    aceptados INTEGER CHECK (aceptados >= 0),
    rechazados INTEGER CHECK (rechazados >= 0),
    omitidos INTEGER CHECK (omitidos >= 0),
    incidencia_total INTEGER CHECK (incidencia_total >= 0),
    controles_superados INTEGER CHECK (controles_superados >= 0),
    controles_fallidos INTEGER CHECK (controles_fallidos >= 0),
    UNIQUE (dispositivo_id, proceso_id, etapa, lote_id, intento),
    CHECK ((intento = 1 AND reejecucion_de IS NULL) OR
           (intento > 1 AND reejecucion_de IS NOT NULL AND reejecucion_de <> id)),
    CHECK ((ventana_inicio_utc IS NULL AND ventana_fin_utc IS NULL AND ventana_ms IS NULL) OR
           (ventana_inicio_utc IS NOT NULL AND ventana_fin_utc IS NOT NULL AND ventana_ms IS NOT NULL
               AND ventana_fin_utc > ventana_inicio_utc)),
    CHECK (serie_id IS NULL OR ventana_ms IS NOT NULL),
    CHECK (
        (estado = 'pendiente' AND inicio_utc IS NULL AND fin_utc IS NULL
            AND resuelto_utc IS NULL AND ultima_actividad_utc IS NULL) OR
        (estado = 'en_ejecucion' AND inicio_utc IS NOT NULL AND fin_utc IS NULL
            AND resuelto_utc IS NULL) OR
        (estado IN ('correcto', 'advertencia', 'fallido') AND inicio_utc IS NOT NULL
            AND fin_utc IS NOT NULL AND resuelto_utc IS NOT NULL) OR
        (estado = 'interrumpido' AND inicio_utc IS NOT NULL AND resuelto_utc IS NOT NULL)
    ),
    CHECK (duracion_ms IS NULL OR fin_utc IS NOT NULL),
    CHECK (leidos IS NULL OR
           coalesce(aceptados, 0) + coalesce(rechazados, 0) + coalesce(omitidos, 0) <= leidos),
    CHECK (leidos IS NULL OR aceptados IS NULL OR rechazados IS NULL OR omitidos IS NULL OR
           aceptados + rechazados + omitidos = leidos)
) STRICT;

CREATE UNIQUE INDEX una_en_curso ON ejecuciones(dispositivo_id)
    WHERE estado = 'en_ejecucion';
CREATE INDEX ejecuciones_resueltas ON ejecuciones(resuelto_utc, id);
CREATE INDEX ejecuciones_comparables ON ejecuciones(
    dispositivo_id, proceso_id, origen_ref, etapa, proceso_version, politica_version,
    serie_id, ventana_ms, ventana_fin_utc DESC
) WHERE estado = 'correcto' AND leidos IS NOT NULL;

CREATE TABLE eventos (
    ejecucion_id TEXT NOT NULL REFERENCES ejecuciones(id),
    secuencia INTEGER NOT NULL CHECK (secuencia >= 1),
    instante_utc TEXT NOT NULL,
    estado TEXT NOT NULL CHECK (estado IN (
        'pendiente', 'en_ejecucion', 'correcto', 'advertencia', 'fallido', 'interrumpido'
    )),
    motivo_id TEXT NOT NULL,
    PRIMARY KEY (ejecucion_id, secuencia)
) STRICT;

CREATE TABLE controles (
    ejecucion_id TEXT NOT NULL REFERENCES ejecuciones(id),
    control_id TEXT NOT NULL,
    ambito_id TEXT NOT NULL,
    regla_version TEXT NOT NULL,
    resultado TEXT NOT NULL CHECK (resultado IN ('superado', 'fallido', 'no_evaluado', 'no_aplica')),
    gravedad TEXT NOT NULL CHECK (gravedad IN ('informativa', 'advertencia', 'bloqueante')),
    PRIMARY KEY (ejecucion_id, control_id, ambito_id)
) STRICT;

CREATE TABLE metricas (
    ejecucion_id TEXT NOT NULL REFERENCES ejecuciones(id),
    metrica_id TEXT NOT NULL,
    ambito_id TEXT NOT NULL,
    formula_version TEXT NOT NULL,
    ventana_id TEXT NOT NULL,
    unidad TEXT NOT NULL CHECK (unidad IN ('filas', 'claves', 'celdas', 'controles', 'ms', 's')),
    valor INTEGER,
    denominador INTEGER CHECK (denominador >= 0),
    calidad_medicion TEXT NOT NULL CHECK (calidad_medicion IN (
        'medida', 'ausente', 'incompleta', 'no_comparable', 'no_aplica'
    )),
    CHECK ((calidad_medicion = 'medida' AND valor IS NOT NULL) OR
           (calidad_medicion <> 'medida' AND valor IS NULL AND denominador IS NULL)),
    PRIMARY KEY (ejecucion_id, metrica_id, ambito_id, ventana_id)
) STRICT;

CREATE TABLE incidencias (
    ejecucion_id TEXT NOT NULL REFERENCES ejecuciones(id),
    regla_id TEXT NOT NULL,
    ambito_id TEXT NOT NULL,
    gravedad TEXT NOT NULL CHECK (gravedad IN ('informativa', 'advertencia', 'bloqueante')),
    cantidad INTEGER NOT NULL CHECK (cantidad > 0),
    PRIMARY KEY (ejecucion_id, regla_id, ambito_id, gravedad)
) STRICT;
