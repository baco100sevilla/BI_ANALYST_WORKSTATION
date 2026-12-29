# BI Analyst Workstation

Repositorio `BI_ANALYST_WORKSTATION`

[Monitor de muestra](FASE_7_2/ETL_CONTROL_CENTER.html) · [Ejemplo de cierre](FASE_7_4/BLOQUE_4/Cierre_BI.html) · [Resultados previstos](docs/VALIDACION.md)

**¿Qué explica una diferencia de 2,50 € entre ventas y el objetivo mensual?**

En enero hay 5.000 ventas y el importe de todas está informado. El motor suma **62.502,50 €** frente a una referencia de **62.500,00 €**. En febrero falta un importe y no existe referencia. El laboratorio permite distinguir un descuadre cuantificado de un mes que aún no se puede conciliar.

**[v1.0.0](https://github.com/baco100sevilla/BI_ANALYST_WORKSTATION/releases/tag/v1.0.0) · [Licencia MIT](LICENSE) · Datos sintéticos · 0 € adicionales**

[Reproducir](docs/REPRODUCCION.md) · [Evidencias](docs/VALIDACION.md) · [Arquitectura e integración](docs/ARQUITECTURA.md) · [Recursos y licencias](docs/RECURSOS.md) · [Cambios](CHANGELOG.md)

![Monitor ETL en Samsung DeX. Resumen sintético con filtros, indicadores de calidad e incidencias.](docs/img/monitor-etl.png)

*Captura del monitor en Samsung DeX. El recorte excluye la interfaz del sistema y la ruta del navegador.*

**Dónde empezar.** Descarga el [ZIP de la versión](https://github.com/baco100sevilla/BI_ANALYST_WORKSTATION/releases/download/v1.0.0/BI_ANALYST_WORKSTATION-v1.0.0.zip), compara su [SHA-256](https://github.com/baco100sevilla/BI_ANALYST_WORKSTATION/releases/download/v1.0.0/BI_ANALYST_WORKSTATION-v1.0.0.zip.sha256) y descomprímelo. Para leer el monitor y el cierre en el navegador abre los HTML desde la carpeta extraída. Los enlaces en la portada de GitHub muestran el código del archivo.

## Vista rápida del repositorio

- [Monitor y material de demostración](FASE_7_2/). Interfaz, datos de prueba y HTML generado.
- [Entradas y SQL de SQLite](FASE_7_4/BLOQUE_1/). Incluye el contraste independiente con Python.
- [DuckDB y su dependencia fijada](FASE_7_4/BLOQUE_2/). Lector de CSV y Parquet.
- [Interfaz SQL](FASE_7_4/BLOQUE_3/). Catálogo sin editor de texto SQL.
- [Cierre, consultas de negocio y favoritos](FASE_7_4/BLOQUE_4/). Destinos de tarjetas y catálogo de solo lectura.

## Para qué sirve

Esta estación local permite a un analista revisar si la carga es válida, contrastar resultados entre motores y preparar una explicación para Finanzas. La edición pública reúne componentes ya probados y ejemplos que se pueden abrir sin cuentas, claves ni conexión a un servidor externo.

| Pregunta | Herramienta | Decisión que facilita |
|---|---|---|
| ¿Qué intentos llegaron a cerrarse? | [Monitor ETL](FASE_7_2/ETL_CONTROL_CENTER.html) | Separar ejecuciones abiertas, fallidas y correctas antes de calcular una tasa. |
| ¿Qué importe puedo defender? | [SQLite y cinco consultas](FASE_7_4/BLOQUE_1/sql/) | Cotejar importes medidos, claves huérfanas y desviaciones con Python. |
| ¿Cambia el resultado al leer Parquet? | [DuckDB](FASE_7_4/BLOQUE_2/motor_duckdb.py) | Contrastar CSV y Parquet sin sumar el mismo lote dos veces. |
| ¿Qué consulta necesito repetir? | [Catálogo y favoritas](FASE_7_4/BLOQUE_4/catalogo.py) | Revisar tablas o volver a una consulta predefinida en su formato guardado. |
| ¿Cómo explico el saldo al cierre? | [Cierre BI](FASE_7_4/BLOQUE_4/Cierre_BI.html) | Conciliar seis meses de ventas, compras, tesorería e inventario con un segundo lote. |

## Primer recorrido sin instalación

Descarga la carpeta del proyecto y abre **ETL_CONTROL_CENTER.html** dentro de **FASE_7_2** en tu navegador. No hace falta instalar nada para consultar las dos demostraciones HTML. GitHub muestra el código fuente del HTML. La navegación interactiva funciona al abrir la copia local.

1. En la vista inicial comprueba que el 72,22 % sale de 13 ejecuciones correctas entre 18 cerradas. Las tres abiertas completan los 21 intentos y quedan fuera del denominador.
2. En **Estado** elige **Fallido**. Debes ver dos intentos. Pulsa **Restablecer** para recuperar los 21.
3. Abre **Cierre_BI.html** en **FASE_7_4/BLOQUE_4**. Compara el flujo de caja con el margen y revisa febrero y mayo en **Inventario**. Los dos paneles y la muestra de ventas pertenecen a ejercicios distintos.

En [la guía para reproducir los resultados](docs/REPRODUCCION.md) puedes pasar de las capturas a las consultas. Para una revisión rápida del modelo abre primero [la conciliación mensual](FASE_7_4/BLOQUE_1/sql/conciliacion.sql).

## Arquitectura local

~~~mermaid
flowchart TD
    A["Historial ETL sintético"] --> B["SQLite local de ensayo"]
    B --> C["Monitor ETL · HTML autónomo"]
    V["10.000 ventas sintéticas"] --> S["SQLite · CSV"]
    V --> D["DuckDB · CSV o Parquet"]
    V --> P["Python · contraste independiente"]
    S --> K["Cinco consultas fijas · 28 celdas"]
    D --> K
    P --> K
    K --> L["Interfaz local en Windows"]
    M["Macro Deck en Samsung DeX"] -->|envía la acción| L
    L --> F["CSV de resultados"]
    T["Cierre sintético semestral"] --> H["Informe BI en HTML"]
    H -->|copia local| X["Samsung DeX"]
    C -->|copia local| X
~~~

El monitor se genera con Python y SQLite. El laboratorio reutiliza el catálogo de cinco consultas y valida el resultado antes de mostrarlo. Las vistas de DuckDB duran lo que dura la conexión. El servidor acepta solo tráfico del propio equipo. El SQL libre permanece deshabilitado. La edición pública no contiene bases operativas, perfiles de dispositivos ni editores de consultas.

## Práctica diaria en Windows y Samsung DeX

Con el equipo encendido, la tablet actúa como mando de Macro Deck. Las tarjetas **Consultar CSV** y **Consultar Parquet** abren los cálculos en el PC. **Explorar tablas** muestra esquema, tipo y volumen. **Consultas guardadas** recuerda el identificador de la consulta y el formato. Las pulsaciones en el dispositivo y la apertura en Chrome quedaron acreditadas en la estación original.

Sin el PC, DeX puede mostrar las copias HTML guardadas en la tablet. En la estación original también se ensayó la consola local de Android en Termux. Esa instalación y el puente USB temporal quedan fuera de esta distribución. La [guía de reproducción](docs/REPRODUCCION.md) explica qué puede repetirse con el paquete.

![Conciliación real del ensayo DuckDB con Parquet en DeX. El lote tiene 10.000 ventas y una diferencia positiva de 2,50 euros.](docs/img/laboratorio-parquet.png)

*La captura corresponde al laboratorio de ventas con Parquet. El origen tenía un importe ausente. El total medido de 124.990,00 € cubre 9.999 ventas.*

**Decisión del caso.** El indicador de enero se puede conciliar. Para febrero, solicita la referencia y el importe pendiente antes de comunicar un total definitivo. El lote completo presenta además una venta cuyo cliente está ausente del maestro. Los controles de ausencias y claves huérfanas se informan por separado.

## Cierre semestral y proyecto relacionado

![Informe de cierre abierto en DeX con ventas, compras, saldo e inventario del semestre sintético.](docs/img/cierre-bi.png)

El margen bruto es positivo y el efectivo disminuye. Con 2.000,00 € de apertura y un flujo de −810,00 €, el banco cierra en 1.190,00 €. El inventario termina en 253 unidades. El [detalle de inventario](docs/img/cierre-inventario.png) señala dos recuentos con diferencias. Para el cierre se usa la última posición de inventario, sin sumar saldos de meses sucesivos.

El origen de este ejercicio es la fase G sintética de [SECURE_ETL_FRAMEWORK](https://github.com/baco100sevilla/SECURE_ETL_FRAMEWORK) · [Versión de referencia](https://github.com/baco100sevilla/SECURE_ETL_FRAMEWORK/releases/tag/v1.0.0). Allí se preparan y controlan los hechos de negocio. Aquí se interpretan los indicadores mediante cuatro consultas de lectura y una instantánea del cierre. Los archivos del proyecto vinculado se obtienen por separado y no son necesarios para la demostración.

| Cierre del semestre | Valor | Criterio |
|---|---:|---|
| Ventas netas | 880,00 € | Suma de las bases de las líneas de venta con signo. |
| Margen bruto | 247,20 € | Ventas menos coste de las líneas. |
| Compras | 1.520,00 € | Base de facturas recibidas, sin impuestos. |
| Flujo neto | -810,00 € | Entradas menos salidas del banco. |

## Qué está comprobado

| Evidencia | Resultado | Alcance |
|---|---|---|
| Monitor de demostración | 4 pruebas de interfaz y generación del HTML | Copia pública aislada. Pruebas de Python, sin automatizar un navegador. |
| SQLite y Python | 5 consultas cotejadas sobre las 10.000 ventas | Copia pública aislada, dos pasadas y exportaciones a un directorio temporal. |
| DuckDB | CSV y Parquet, 28 valores coincidentes por formato | Adaptador de esta edición y entorno DuckDB ya presente en el equipo de revisión. |
| Cierre BI | 42 valores SQL/Python y 36 referencias DAX mensuales | Registro histórico del mismo lote. No se repitió Power BI Desktop para la edición pública. |
| Windows y DeX | Navegación, consultas, cinco CSV coincidentes y recuperación de una favorita | Ensayos de la estación original con datos sintéticos. |

La estación original obtuvo **93/100 · APTO para práctica profesional simulada**. Es una valoración interna del alcance completo. La edición pública es una selección reproducible. No se ha certificado un despliegue empresarial ni se ha probado una instalación desde cero en otro PC.

## Límites de la entrega

- Catálogo y ficheros sintéticos cerrados. No admite consultas escritas por el usuario ni rutas arbitrarias desde el laboratorio.
- El laboratorio web requiere Windows de 64 bits. SQLite admite CSV. DuckDB admite CSV y Parquet. El ejercicio de escritorio usa un entorno existente o uno que el lector prepare por su cuenta.
- La integración con Macro Deck se ilustra mediante destinos locales. Los perfiles privados, los certificados y el paquete de iconos no se distribuyen.
- La tablet muestra instantáneas al abrir los HTML. Para ejecutar el motor Windows desde el navegador Android, el ensayo original requirió un enlace USB temporal.
- La edición incluye código y capturas propias bajo [MIT](LICENSE). Las licencias de dependencias externas y los límites de la integración se describen en [Recursos y licencias](docs/RECURSOS.md).
