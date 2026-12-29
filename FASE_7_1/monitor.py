"""Coordinación de una ejecución con un único propietario local."""

from dataclasses import replace
import time

from dominio import Control, ErrorMonitor, PERFILES, Observacion, fallo, metrica, utc, uuid_id


class Monitor:
    def __init__(self, repositorio, *, reloj=utc, monotono=time.monotonic_ns):
        self.repo = repositorio
        self.reloj = reloj
        self.monotono = monotono

    def recuperar(self):
        with self.repo.propietario():
            return self.repo.recuperar_huerfana(self.reloj())

    def ejecutar(self, ejecucion, proceso, preparar):
        ejecucion = uuid_id(ejecucion)
        with self.repo.propietario():
            self.repo.recuperar_huerfana(self.reloj())
            actual = self.repo.estado(ejecucion)
            if actual["proceso_id"] != proceso:
                raise ErrorMonitor("adaptador_no_corresponde")
            if actual["estado"] != "pendiente":
                return actual
            operacion = preparar()
            if operacion is None:
                return actual
            inicio = self.monotono()
            self.repo.iniciar(ejecucion, self.reloj())
            try:
                observacion = operacion()
                if type(observacion) is not Observacion:
                    raise ErrorMonitor("observacion_invalida")
            except Exception:
                # El error de una integración no debe dejar una traza con datos de entrada.
                observacion = fallo("error_adaptador")
            duracion = (self.monotono() - inicio) // 1_000_000
            observacion = self.completar(actual, observacion, duracion)
            return self.repo.cerrar(ejecucion, observacion, self.reloj(), duracion)

    def completar(self, actual, observacion, duracion):
        perfil = PERFILES[actual["proceso_id"]]
        controles = observacion.controles
        disponibles = {c.control_id for c in controles if c.ambito_id == "entrada"}
        controles += tuple(
            Control(codigo, "no_evaluado") for codigo in perfil.controles if codigo not in disponibles
        )
        totales = [c.resultado for c in controles if c.resultado != "no_aplica"]
        completos = bool(totales) and "no_evaluado" not in totales
        base = self.repo.linea_base(actual) if observacion.leidos is not None else None
        diferencia = observacion.leidos - base if base is not None else None
        rendimiento_base = duracion if observacion.leidos is not None else None
        medidas = (
            metrica("controles_fallidos", totales.count("fallido") if completos else None,
                    len(totales) if completos else None, ambito="ejecucion", causa="incompleta"),
            metrica("volumen_base", base, ambito="ejecucion"),
            metrica("variacion_volumen", diferencia, base, ambito="ejecucion", causa="no_comparable"),
            metrica("rendimiento_extremo_a_extremo", observacion.leidos, rendimiento_base,
                    ambito="ejecucion"),
        )
        return replace(observacion, controles=controles, metricas=(*observacion.metricas, *medidas))
