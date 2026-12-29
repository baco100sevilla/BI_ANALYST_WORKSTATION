# Arquitectura y decisiones de análisis

[Proyecto](../README.md) · [Reproducción](REPRODUCCION.md) · [Evidencia](VALIDACION.md)

## 1. Medir una ejecución ETL

El motor en [FASE_7_1](../FASE_7_1/) modela los intentos y almacena su historial en SQLite. El [generador de la demo](../FASE_7_2/fixtures/datos_sinteticos.py) crea dos orígenes ficticios, prepara el historial temporal y entrega una instantánea al renderizador. El [panel](../FASE_7_2/dashboard/) ofrece resumen, ejecuciones, calidad, incidencias y fuentes. La vista es un corte temporal. Se conserva el identificador de cada intento para distinguir los reintentos de una carga distinta.

El denominador del porcentaje de éxito son los **intentos cerrados**. En la demostración, de 21 intentos, 18 cerraron y 13 terminaron correctamente. Para revisar una anomalía, selecciona el estado, entra en Ejecuciones y mira el detalle antes de atribuir un fallo de transformación a los datos. El KPI de registros aceptados depende de la cobertura informada por cada fuente. Una cifra desconocida no equivale a cero.

El HTML incluye estilos y guion locales con una política de seguridad de contenido. No necesita CDN ni abre un puerto. Solo se distribuye el generador de ensayo. La configuración de un origen privado, los lotes operativos y sus históricos quedan fuera del repositorio.

## 2. Un lote, cinco controles

El lote tiene un registro por venta. Las claves de cliente permitidas y la referencia de enero están en [referencia.json](../FASE_7_4/BLOQUE_1/datos/referencia.json). Los importes se expresan como enteros en céntimos. En el navegador se muestran en euros.

| Consulta fija | Regla | Lectura del caso |
|---|---|---|
| [Total](../FASE_7_4/BLOQUE_1/sql/total_ventas.sql) | Contar filas e importes y sumar los valores medidos | 10.000 ventas, 9.999 importes y 12.499.000 céntimos conocidos. |
| [Por periodo](../FASE_7_4/BLOQUE_1/sql/ventas_por_periodo.sql) | Agrupar por año y mes antes de comparar | Enero aporta 5.000 importes y febrero 4.999. |
| [Nulos](../FASE_7_4/BLOQUE_1/sql/nulos.sql) | Contar ausencias por columna | Una clave de cliente y un importe sin informar. No se presume que falten en la misma venta. |
| [Claves huérfanas](../FASE_7_4/BLOQUE_1/sql/huerfanas.sql) | Buscar claves informadas sin coincidencia en clientes | Una venta asociada a C99. La clave nula no entra en este recuento. |
| [Conciliación](../FASE_7_4/BLOQUE_1/sql/conciliacion.sql) | Comparar el total mensual con la referencia disponible | 6.250.250 − 6.250.000 = +250 céntimos en enero. Febrero no aporta una segunda referencia. |

El archivo CSV y el fichero Parquet son dos representaciones de las mismas ventas. SQLite carga el primero. DuckDB registra vistas temporales de ventas, clientes y referencia a partir del formato elegido. Los archivos de referencia de esta edición conservan los agregados históricos y fijan las nuevas huellas de las copias depuradas.

### Condiciones de ejecución

El servidor usa rutas autorizadas en el bucle local IPv4. La interfaz envía identificadores de motor y formato. El proceso de análisis hereda el límite de tiempo y las cuotas de Windows. DuckDB se configura en memoria, con un hilo, 256 MiB internos y extensiones automáticas deshabilitadas. El límite del proceso hijo es de 384 MiB, el mínimo de RAM libre es 512 MiB y el plazo del lote es 15 s. Hay límites de 20 filas y 16 KiB en la salida de datos de cada lote del laboratorio.

El procesador coteja las huellas de fuentes, código y resultado patrón y rechaza selecciones fuera del catálogo. Los CSV de salida se identifican con las cinco consultas. La exploración devuelve nombres, tipos y recuentos. Las favoritas guardan un nombre preautorizado y un formato. El entorno presupone un PC de confianza. La huella comprueba cambios respecto al inventario disponible y no sustituye una firma de autor ni un aislamiento de SQL arbitrario.

## 3. Cierre BI y relación con SECURE_ETL_FRAMEWORK

La práctica de cierre parte de la salida sintética de la fase G de [SECURE_ETL_FRAMEWORK](https://github.com/baco100sevilla/SECURE_ETL_FRAMEWORK). Es una muestra diferente de las 10.000 ventas del laboratorio. El ejercicio de seis meses contempla 18 líneas de venta, 24 documentos, 181 jornadas bancarias y 24 posiciones de inventario.

| Medida | Grano y fórmula | Evidencia incluida |
|---|---|---|
| Ventas y margen | Línea con signo, base menos coste histórico | [Ventas](../FASE_7_4/BLOQUE_4/sql/ventas.sql) |
| Compras | Base de documentos recibidos, sin cuota | [Compras](../FASE_7_4/BLOQUE_4/sql/compras.sql) |
| Flujo y saldo | Entradas menos salidas del mes y saldo del último día | [Tesorería](../FASE_7_4/BLOQUE_4/sql/tesoreria.sql) |
| Inventario | Cantidad por producto y almacén en el último corte mensual. Se cuentan diferencias de recuento. | [Inventario](../FASE_7_4/BLOQUE_4/sql/inventario.sql) |

Las cuatro consultas se muestran también en la [instantánea](../FASE_7_4/BLOQUE_4/Cierre_BI.html). No se distribuye un conector a la máquina del autor. Los SELECT esperan las relaciones sintéticas del modelo de origen y referencias numéricas en su formato previsto. Para inspeccionar su significado basta con el HTML. La reproducción completa del modelo semántico y sus entradas requiere el proyecto independiente y su documentación.

## Macro Deck

En la configuración original, el cliente gratuito del navegador en Samsung DeX pulsa una tarjeta. El host del PC inicia el lanzador de Windows sin elevación. La página se abre en el navegador de Windows. La tablet puede mostrar el cierre aparte si se copia el HTML. No se distribuyen dispositivos autorizados, estados de sesión ni perfiles listos para importar.

| Acción en DeX | Aplicación del PC | Argumentos o destino |
|---|---|---|
| Monitor ETL | Navegador local | Abrir la [demostración HTML](../FASE_7_2/ETL_CONTROL_CENTER.html). La edición omite la conexión operativa. |
| Consultar CSV | Python de DuckDB | `-I -B -X utf8 abrir_laboratorio.py csv` |
| Consultar Parquet | Python de DuckDB | `-I -B -X utf8 abrir_laboratorio.py parquet` |
| Explorar tablas | Python de DuckDB | `-I -B -X utf8 catalogo.py tablas` |
| Consultas guardadas | Python de DuckDB | `-I -B -X utf8 catalogo.py guardadas` |
| Cierre BI | Navegador local | [Cierre sintético de solo lectura](../FASE_7_4/BLOQUE_4/Cierre_BI.html). El recálculo privado de la estación queda excluido. |

Para las cuatro acciones Python, el ejecutable relativo es `FASE_7_4/BLOQUE_2/.venv/Scripts/python.exe` y el directorio de trabajo es `FASE_7_4/BLOQUE_4`. En una instalación propia elige el intérprete mediante el selector de archivos de Macro Deck. Las rutas se resuelven desde la raíz de la copia local. Usa solo acciones nativas, sin privilegios administrativos. La referencia de integración no necesita plugins, iconos ni servicios de terceros.

## Alcance profesional

Los problemas simulados permiten defender una conciliación, una regla de calidad y una decisión de cierre. Quedan fuera una conexión empresarial, credenciales reales, escritura en bases productivas, importación de ficheros arbitrarios, edición SQL libre y publicación de modelos en la nube.


Las rutas de uso diario se describen para una copia local. Una cuenta en GitHub no es necesaria para abrir los informes descargados.
