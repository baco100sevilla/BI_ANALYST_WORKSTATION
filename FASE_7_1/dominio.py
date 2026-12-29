"""Contrato y reglas del monitor. Sin acceso a archivos, SQLite ni plataforma."""

from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID, uuid4


MAX_ENTERO = (1 << 53) - 1
TERMINALES = ("correcto", "advertencia", "fallido", "interrumpido")
GRAVEDADES = ("informativa", "advertencia", "bloqueante")
RESULTADOS = ("superado", "fallido", "no_evaluado", "no_aplica")
SIN_MEDIDA = ("ausente", "incompleta", "no_comparable", "no_aplica")
CONTROLES_CSV = ("estructura_csv", "nulos_csv", "duplicados_csv")
CONTROLES_ETL = tuple(f"C{i:02}" for i in range(1, 8))
CONTROLES_F = ("C01", "C08")
AMBITOS = {"ejecucion", "entrada", *(f"campo_{i:02}" for i in range(1, 17))}
REGLAS = {
    *CONTROLES_CSV, *CONTROLES_ETL, *CONTROLES_F, "entrada_invalida", "entrada_cambiada",
    "limite_entrada", "limite_tiempo", "adaptador_incompatible", "resumen_incompatible",
    "hallazgo_etl", "reenvio_sin_identidad", "telemetria_ausente", "error_adaptador",
}
# Cada métrica fija unidad, si admite signo y si valor/denominador es porcentaje.
METRICAS = {
    "filas_mal_formadas": ("filas", False, True),
    "nulos": ("celdas", False, True),
    "clave_incompleta": ("filas", False, True),
    "grupos_duplicados": ("claves", False, False),
    "filas_en_grupos_duplicados": ("filas", False, True),
    "excedentes_duplicados": ("filas", False, True),
    "filas_rechazadas": ("filas", False, True),
    "filas_repetidas": ("filas", False, False),
    "filas_obsoletas": ("filas", False, False),
    "filas_posteriores": ("filas", False, False),
    "valores_invalidos": ("filas", False, True),
    "referencias_huerfanas": ("filas", False, True),
    "conciliacion_diferencia": ("filas", True, False),
    "controles_fallidos": ("controles", False, True),
    "antiguedad": ("s", False, False),
    "volumen_base": ("filas", False, False),
    "variacion_volumen": ("filas", True, True),
    "rendimiento_extremo_a_extremo": ("filas", False, False),
}


class ErrorMonitor(Exception):
    """Error público. Solo se imprime un código fijo del monitor."""


def exigir(condicion, codigo="contrato_invalido"):
    if not condicion:
        raise ErrorMonitor(codigo)


def entero(valor, *, opcional=False, negativo=False):
    if opcional and valor is None:
        return None
    minimo = -MAX_ENTERO if negativo else 0
    exigir(type(valor) is int and minimo <= valor <= MAX_ENTERO)
    return valor


def uuid_id(valor=None):
    if valor is None:
        return str(uuid4())
    try:
        exigir(type(valor) is str and str(UUID(valor)) == valor, "id_invalido")
    except ValueError:
        raise ErrorMonitor("id_invalido") from None
    return valor


def utc(ahora=None):
    ahora = datetime.now(timezone.utc) if ahora is None else ahora
    exigir(ahora.tzinfo is not None, "fecha_invalida")
    return ahora.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def fecha_utc(valor):
    try:
        fecha = datetime.fromisoformat(valor)
        exigir(utc(fecha) == valor, "fecha_invalida")
        return fecha
    except (TypeError, ValueError, OverflowError):
        raise ErrorMonitor("fecha_invalida") from None


def milisegundos(delta):
    return (delta.days * 86400 + delta.seconds) * 1000 + delta.microseconds // 1000


def razon(numerador, denominador, factor):
    if numerador is None or not denominador:
        return None
    valor = Decimal(numerador) * factor / denominador
    return str(valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


@dataclass(frozen=True)
class Perfil:
    proceso_id: str
    proceso_version: str
    origen_ref: str
    etapa: str
    controles: tuple[str, ...]
    politica_version: str = "1"


PERFILES = {
    "csv_calidad": Perfil("csv_calidad", "2.2", "csv_local", "diagnostico", CONTROLES_CSV),
    "secure_staging": Perfil("secure_staging", "D1-1", "secure_etl_sintetico", "staging", CONTROLES_ETL),
    "secure_f": Perfil("secure_f", "F-1", "secure_etl_f_sintetico", "conciliacion", CONTROLES_F),
}


@dataclass(frozen=True)
class Solicitud:
    solicitud_id: str
    proceso_id: str
    lote_id: str
    reejecucion_de: str | None = None
    ventana_inicio_utc: str | None = None
    ventana_fin_utc: str | None = None
    serie_id: str | None = None

    def __post_init__(self):
        exigir(self.solicitud_id is not None and self.lote_id is not None, "id_invalido")
        uuid_id(self.solicitud_id)
        uuid_id(self.lote_id)
        if self.reejecucion_de is not None:
            uuid_id(self.reejecucion_de)
        exigir(self.proceso_id in PERFILES, "proceso_no_admitido")
        exigir((self.ventana_inicio_utc is None) == (self.ventana_fin_utc is None), "ventana_invalida")
        if self.serie_id is not None:
            uuid_id(self.serie_id)
            exigir(self.ventana_inicio_utc is not None, "ventana_invalida")
        if self.ventana_inicio_utc is not None:
            exigir(0 < self.ventana_ms <= milisegundos(timedelta(days=366)), "ventana_invalida")

    @property
    def ventana_ms(self):
        if self.ventana_inicio_utc is not None:
            return milisegundos(fecha_utc(self.ventana_fin_utc) - fecha_utc(self.ventana_inicio_utc))
        return None

    def datos(self):
        datos = asdict(self)
        perfil = PERFILES[self.proceso_id]
        datos.update(
            proceso_version=perfil.proceso_version, origen_ref=perfil.origen_ref,
            etapa=perfil.etapa, politica_version=perfil.politica_version, ventana_ms=self.ventana_ms,
        )
        return datos


@dataclass(frozen=True)
class Control:
    control_id: str
    resultado: str
    gravedad: str = "advertencia"
    ambito_id: str = "entrada"
    regla_version: str = "1"

    def __post_init__(self):
        exigir(
            self.control_id in {*CONTROLES_CSV, *CONTROLES_ETL, *CONTROLES_F, "lectura"} and
            self.resultado in RESULTADOS and self.gravedad in GRAVEDADES and
            self.ambito_id in AMBITOS and self.regla_version == "1"
        )


@dataclass(frozen=True)
class Incidencia:
    regla_id: str
    gravedad: str
    cantidad: int = 1
    ambito_id: str = "entrada"

    def __post_init__(self):
        exigir(self.regla_id in REGLAS and self.gravedad in GRAVEDADES and self.ambito_id in AMBITOS)
        exigir(entero(self.cantidad) > 0)


@dataclass(frozen=True)
class Metrica:
    metrica_id: str
    ambito_id: str
    unidad: str
    valor: int | None
    denominador: int | None
    calidad_medicion: str
    formula_version: str = "1"
    ventana_id: str = "lote_actual"

    def __post_init__(self):
        exigir(self.metrica_id in METRICAS and self.ambito_id in AMBITOS)
        unidad, negativo, porcentaje = METRICAS[self.metrica_id]
        exigir(self.unidad == unidad and self.formula_version == "1" and self.ventana_id == "lote_actual")
        if self.calidad_medicion == "medida":
            entero(self.valor, negativo=negativo)
            entero(self.denominador, opcional=True)
            if porcentaje and not negativo and self.denominador is not None:
                exigir(self.valor <= self.denominador)
        else:
            exigir(self.calidad_medicion in SIN_MEDIDA and self.valor is None and self.denominador is None)

    def publica(self):
        return proyectar_metrica(asdict(self))


def proyectar_metrica(fila):
    fila = dict(fila)
    metrica_id = fila["metrica_id"]
    valor, base = fila["valor"], fila["denominador"]
    fila["porcentaje"] = razon(valor, base, 100) if METRICAS[metrica_id][2] else None
    if metrica_id == "rendimiento_extremo_a_extremo":
        fila["filas_por_segundo"] = razon(valor, base, 1000)
    return fila


def metrica(nombre, valor, denominador=None, *, ambito="entrada", causa="ausente"):
    exigir(nombre in METRICAS)
    return Metrica(
        nombre, ambito, METRICAS[nombre][0], valor, denominador, "medida" if valor is not None else causa
    )


@dataclass(frozen=True)
class Observacion:
    controles: tuple[Control, ...] = ()
    metricas: tuple[Metrica, ...] = ()
    incidencias: tuple[Incidencia, ...] = ()
    leidos: int | None = None
    aceptados: int | None = None
    rechazados: int | None = None
    omitidos: int | None = None
    incidencias_completas: bool = True
    aviso: bool = False

    def __post_init__(self):
        cifras = self.aceptados, self.rechazados, self.omitidos
        for numero in (self.leidos, *cifras):
            entero(numero, opcional=True)
        if self.leidos is not None:
            total = sum(n for n in cifras if n is not None)
            exigir(total <= self.leidos)
            if all(n is not None for n in cifras):
                exigir(total == self.leidos)
        for coleccion, tipo, campos in (
            (self.controles, Control, ("control_id", "ambito_id")),
            (self.metricas, Metrica, ("metrica_id", "ambito_id", "ventana_id")),
            (self.incidencias, Incidencia, ("regla_id", "ambito_id", "gravedad")),
        ):
            exigir(type(coleccion) is tuple and all(type(item) is tipo for item in coleccion))
            claves = {tuple(getattr(item, campo) for campo in campos) for item in coleccion}
            exigir(len(claves) == len(coleccion))
        exigir(type(self.aviso) is bool and type(self.incidencias_completas) is bool)
        entero(sum(i.cantidad for i in self.incidencias))

    @property
    def estado(self):
        if any(c.resultado == "fallido" and c.gravedad == "bloqueante" for c in self.controles):
            return "fallido"
        if any(i.gravedad == "bloqueante" for i in self.incidencias):
            return "fallido"
        if self.aviso or any(c.resultado != "superado" and c.resultado != "no_aplica" for c in self.controles):
            return "advertencia"
        if any(i.gravedad == "advertencia" for i in self.incidencias):
            return "advertencia"
        return "correcto"

    def totales(self):
        resultados = [c.resultado for c in self.controles]
        evaluados = any(r in ("superado", "fallido") for r in resultados)
        return (
            sum(i.cantidad for i in self.incidencias) if self.incidencias_completas else None,
            resultados.count("superado") if evaluados else None,
            resultados.count("fallido") if evaluados else None,
        )


def fallo(codigo):
    return Observacion(
        controles=(Control("lectura", "fallido", "bloqueante"),),
        incidencias=(Incidencia(codigo, "bloqueante"),),
    )
