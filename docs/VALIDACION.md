# Resultados y límites de validación

[Volver al proyecto](../README.md) · [Cómo repetir los ejercicios](REPRODUCCION.md)

## Lectura de resultados

| Control | Resultado | Procedencia |
|---|---|---|
| Generación del monitor | Se creó el HTML con la rutina de muestra en una copia de revisión, sin historial operativo. | Edición pública |
| Pruebas del panel | Cuatro pruebas de Python correctas. Cubren consistencia de lectura, HTML local y protección de contenido, exportación y agrupación de lotes. | Edición pública |
| Ventas sintéticas | 10.000 filas en ambos formatos. Se verificaron todas las columnas y posiciones en orden, incluidos los vacíos. | Edición pública |
| SQLite | El cálculo independiente de Python coincide con las cinco consultas. Dos ejecuciones dieron CSV idénticos. | Edición pública |
| DuckDB | 10.000 filas en CSV y otras tantas en su copia Parquet. Cero discrepancias entre los 28 valores de cada lectura y la referencia de SQLite. | Edición pública, con la dependencia preexistente |
| Monitor Android | Cinco vistas autónomas acreditadas. La prueba sin USB, redes ni PC se limitó al ejercicio autónomo. | Estación original |
| Una consulta favorita en Windows | Total de ventas en Parquet persistió al reiniciar el catálogo. Se retiró la favorita de prueba. | Estación original |
| Cierre mensual | Siete medidas por seis meses entre SQL y Python. Seis medidas por seis meses frente a un patrón DAX acreditado. | Estación original, Desktop histórico |

Los ejemplos de prueba y sus resultados esperados están en [la prueba SQLite](../FASE_7_4/BLOQUE_1/prueba.py), el [contraste de Python](../FASE_7_4/BLOQUE_1/comprobar_python.py) y el [registro de referencia de DuckDB](../FASE_7_4/BLOQUE_2/RESULTADOS_WINDOWS.json). Los controles anteriores y posteriores a la lectura permiten detectar modificaciones de los ficheros de entrada. Las referencias públicas omiten fechas de sesión, mediciones privadas, entornos locales y registros de importación.

## Caso de ventas

| Periodo | Ventas | Con importe | Importe medido | Referencia | Resultado |
|---|---:|---:|---:|---:|---|
| Enero de 2026 | 5.000 | 5.000 | 62.502,50 € | 62.500,00 € | Descuadre de +2,50 € |
| Febrero de 2026 | 5.000 | 4.999 | 62.487,50 € | Sin referencia | Sin contraste disponible |
| Suma del lote | 10.000 | 9.999 | 124.990,00 € | No comparable | No se emite un porcentaje global |

La clave C99 es deliberadamente huérfana. El lote tiene una clave ausente y un importe ausente. La consulta de conciliación solo devuelve los periodos con referencia. El resultado representa importes medidos. Las cantidades de enero y febrero no son la serie de cierre BI.

## Cómo se separan las pruebas

- **Revisión de la copia pública.** Se trabajó sobre un directorio independiente con intérpretes disponibles. Se verificaron los módulos incluidos, la lectura de la muestra y los resultados de SQLite y DuckDB. Las órdenes de preparación de un entorno nuevo no se ejecutaron. Este paquete no incorpora instaladores.
- **Acreditación de la estación.** Se registraron cinco salidas sintéticas iguales entre PC y tablet. En la práctica original se probaron las tarjetas por pulsaciones ADB sobre el cliente web de Samsung DeX. Chrome mostró el resultado en el PC. No se repitió el emparejamiento durante la preparación de la edición pública. No se distribuye el historial de eventos.
- **Power BI.** Los 36 importes y recuentos de referencia corresponden al DAX histórico del mismo lote y no a una nueva sesión de Desktop. El flujo de efectivo se contrastó solo entre SQL y Python. La versión pública conserva el resultado sintético y las consultas, sin PBIX, PBIP ni herramientas de administración.
- **Criterio de aceptación.** El 93/100 se refiere al uso simulado en el equipo original. Se descontaron puntos por las mediciones incompletas del navegador, una reconexión USB que requirió recarga, el carácter histórico del cotejo Desktop y la cobertura parcial del panel de automatización. No es una nota de rendimiento de estas copias.

## Procedencia visual

Las imágenes muestran ejercicios sintéticos capturados en una Samsung con DeX. La portada recorta las barras de Android y del navegador. Las otras tres proceden de capturas de la ventana de contenido, con sus colores y cifras originales. No se reconstruyeron interfaces ni importes. La generación de la demo puede cambiar identificadores técnicos respecto a la prueba capturada. Los recuentos y las reglas de negocio son la referencia para comparar.


## Alcance de la revisión de la edición v1.0.0

Se revisaron las capturas conservadas y la estructura de sus PNG. La captura de portada se recortó para excluir las barras del dispositivo y la ruta de apertura. Las tres imágenes de resultados proceden del área de contenido y coinciden por SHA-256 con los archivos del ensayo.

Las comprobaciones de interacción de Macro Deck, DeX y el navegador de Windows, la continuidad USB y el contraste DAX pertenecen a los registros históricos. No se conectaron dispositivos ni se ejecutó Power BI en esta preparación. La reproducción de Python se hizo en una copia limpia de los ficheros seleccionados sobre el equipo disponible. Falta un ensayo de instalación desde cero en otro PC. No se certifican tiempos de respuesta empresariales.

### Verificación de publicación

La última revisión se limitó a comparar el inventario de partida, examinar la licencia, revisar el contenido frente a indicadores de privacidad y comprobar enlaces, imágenes y archivos. Las comprobaciones de empaquetado no cuentan como pruebas adicionales del motor. El detalle de la muestra de enero y febrero corresponde al laboratorio de ventas. La conciliación semestral y las pruebas con dispositivos corresponden a sus respectivos ejercicios.

La copia pública no incluye el estado de emparejamiento, las claves de certificados, los perfiles privados de Macro Deck ni configuración de acceso a una red. Recrear esos ajustes depende del equipo del lector.
