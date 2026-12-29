# Reproducción local · v1.0.0

[Volver al proyecto](../README.md) · [Qué se comprobó](VALIDACION.md)

Utiliza una copia nueva de la carpeta, en una ruta local con escritura. Ejecuta las órdenes desde la raíz, donde está el README. La versión preparada usa UTF-8. No reformatees los archivos de los bloques 1 y 2, ya que el laboratorio coteja sus bytes antes de abrir las fuentes.

## 1. Sin dependencias adicionales

Abre [Monitor ETL](../FASE_7_2/ETL_CONTROL_CENTER.html) y [Cierre BI](../FASE_7_4/BLOQUE_4/Cierre_BI.html) en Chrome o Edge desde el explorador de archivos. Ambos contienen los datos de demostración. Si estás en DeX, copia los dos HTML a Descargas por USB y entra por **Mis archivos → Descargas**. No necesitan un servidor.

Con Python 3.12 de 64 bits, abre PowerShell desde la raíz y ejecuta estos comandos por separado. Para repetir la interfaz del monitor se usan datos de prueba temporales y un destino de demostración. Conserva una copia aparte si habías editado ese HTML.

~~~powershell
py -3.12 -I -B -X utf8 FASE_7_2/tests/test_dashboard.py
py -3.12 -I -B -X utf8 FASE_7_4/BLOQUE_1/comprobar_python.py
py -3.12 -I -B -X utf8 FASE_7_4/BLOQUE_1/prueba.py
~~~

El primer comando debe terminar en **OK**. El segundo coteja todas las filas con una implementación independiente en Python y devuelve un JSON con el dictamen **APTO**. El tercero comprueba dos cargas y la igualdad de las exportaciones en un directorio temporal. Usa SQLite integrado en Python. Para volver a generar exclusivamente la demostración del monitor:

~~~powershell
py -3.12 -I -B -X utf8 FASE_7_2/fixtures/datos_sinteticos.py
~~~

El directorio temporal lo gestiona la biblioteca estándar. La salida se escribe en `FASE_7_2/ETL_CONTROL_CENTER.html`. Los datos se generan desde las muestras de esta entrega. En las pruebas de esta edición se utilizó Python 3.12.14 sobre Windows. Las pruebas sobre la tablet corresponden al equipo del proyecto original.

## 2. DuckDB y el laboratorio en Windows x64

El motor requiere DuckDB 2.0.1. La única dependencia externa de Python está fijada por versión y SHA-256 en [requirements.txt](../FASE_7_4/BLOQUE_2/requirements.txt). El hash corresponde a la rueda del ensayo Windows. El paquete no lleva un entorno virtual ni binarios instalables. Si ya tienes un entorno compatible en la ruta indicada puedes reutilizarlo. Para preparar otro, estos comandos necesitan una rueda compatible y aprobada. En esta entrega no se instaló software.

~~~powershell
py -3.12 -m venv FASE_7_4/BLOQUE_2/.venv
$py = ".\FASE_7_4/BLOQUE_2/.venv/Scripts/python.exe"
& $py -m pip install --no-deps --only-binary=:all: --require-hashes -r .\FASE_7_4/BLOQUE_2/requirements.txt
~~~

Para preparación sin red, sustituye el último comando por el siguiente. La carpeta indicada debe contener la rueda compatible y previamente obtenida por el usuario.

~~~powershell
& $py -m pip install --no-index --find-links .\ruedas --no-deps --only-binary=:all: --require-hashes -r .\FASE_7_4/BLOQUE_2/requirements.txt
~~~

No fuerces la instalación si el artefacto no existe o su huella difiere. Puedes utilizar el monitor, SQLite y los HTML sin DuckDB. El acceso al índice de paquetes solo interviene si eliges la preparación en línea. El tratamiento de datos ocurre en local.

Para el ensayo completo de DuckDB se necesita la estructura exacta **FASE_7_4/BLOQUE_2/.venv**. En cada consola nueva vuelve a definir `$py`. Para el adaptador aislado usa esta reproducción en PowerShell:

~~~powershell
$py = ".\FASE_7_4/BLOQUE_2/.venv/Scripts/python.exe"
Push-Location .\FASE_7_4/BLOQUE_2
try {
    & .\.venv\Scripts\python.exe -I -B -X utf8 -c "import sys,pathlib; sys.path.insert(0,str(pathlib.Path.cwd())); import motor_duckdb as m; print(m.ejecutar('csv')['resultados']); print(m.ejecutar('parquet')['resultados'])"
} finally {
    Pop-Location
}
~~~

La selección de formatos anterior está fijada. El motor coteja cada consulta con las tablas de referencia de la muestra. Abre la interfaz mediante:

~~~powershell
& $py -I -B -X utf8 .\FASE_7_4/BLOQUE_3/servidor.py
~~~

Abre `http://127.0.0.1:17433/` **en el mismo PC**. Elige un motor y un formato, pulsa **Ejecutar** y comprueba la confirmación de cinco consultas y 28 valores. Elige **Conciliación**, pulsa **Descargar CSV** y revisa que enero tenga 250 céntimos de diferencia. El botón para guardar cinco CSV usa `FASE_7_4/BLOQUE_3/evidencias/CSV/`. Si has descomprimido el ZIP con una herramienta que omite carpetas vacías, comprueba que existe ese directorio. Cierra la sesión con Ctrl+C.

## 3. Accesos de consulta y catálogo

Desde Windows puedes ejecutar los mismos destinos de las tarjetas. Usa una opción por lanzamiento. La primera consola queda abierta mientras se sirve el laboratorio. Las siguientes pulsaciones de un mismo grupo reutilizan su sesión local.

~~~powershell
$py = ".\FASE_7_4/BLOQUE_2/.venv/Scripts/python.exe"
& $py -I -B -X utf8 .\FASE_7_4/BLOQUE_4/abrir_laboratorio.py csv
& $py -I -B -X utf8 .\FASE_7_4/BLOQUE_4/abrir_laboratorio.py parquet
& $py -I -B -X utf8 .\FASE_7_4/BLOQUE_4/catalogo.py tablas
& $py -I -B -X utf8 .\FASE_7_4/BLOQUE_4/catalogo.py guardadas
~~~

Los accesos de formato abren el puerto local 17434. Las vistas de catálogo usan 17435. Terminan al cabo de una hora. En **Consultas guardadas**, elige una consulta de la lista, selecciona Parquet, guárdala y vuelve a abrir esa vista. Usa **Quitar favorita** para deshacer la selección. Los identificadores y formatos se guardan en la copia de trabajo del PC. No se distribuyen favoritos previos.

Para revisar las preferencias con ficheros temporales y comprobar las rutas autorizadas usa el [ensayo del catálogo](../FASE_7_4/BLOQUE_4/pruebas_catalogo.py):

~~~powershell
& $py -I -B -X utf8 .\FASE_7_4/BLOQUE_4/pruebas_catalogo.py
~~~

## 4. DeX y Macro Deck

Puedes reproducir las vistas autónomas sin emparejamiento. Para usar la tablet como mando necesitas tu propia instancia de Macro Deck y un cliente web ya autorizado en una red privada de confianza. Sigue las instrucciones del fabricante para tu instalación. Mantén activas la validación del certificado, la autenticación y las reglas locales. No reenvíes los puertos del laboratorio hacia la red.

La [tabla de acciones](ARQUITECTURA.md#macro-deck) sirve como referencia para asignar acciones a un perfil nuevo del lector. Cada destino ejecuta en el PC un archivo ya incluido. El paquete evita exportar identificadores, favicons de terceros, información de emparejamiento y rutas de la estación original.

## 5. Qué hacer si falla

| Indicación | Acción segura |
|---|---|
| Huella inesperada | Vuelve a una copia íntegra. Revisa las terminaciones de línea y los ficheros de referencia. No desactives la validación. |
| No aparece DuckDB | Comprueba versión, arquitectura del intérprete y ubicación de .venv. Para SQLite usa el ejercicio del primer bloque. |
| Mensaje de recursos o tiempo | Cierra las aplicaciones que ya no uses y vuelve a intentarlo con el lote original. Conserva los límites. |
| Página sin servidor | Abre la tarjeta o inicia el servidor correspondiente. En la tablet el bucle local apunta a la propia tablet. |
| Cierre BI sin actualizar | Se distribuye una instantánea del semestre. El proyecto de origen está enlazado desde el README. |

Para descartar la práctica, cierra las sesiones y retira únicamente tu copia descomprimida, previa conservación de los resultados que necesites. Los entornos, bases de ensayo, preferencias y exportaciones que aparezcan durante la práctica deben permanecer fuera del control de versiones.

## Comprobación antes de la ejecución local

Descarga el ZIP adjunto a la [Release v1.0.0](https://github.com/baco100sevilla/BI_ANALYST_WORKSTATION/releases/tag/v1.0.0) y su fichero de huella en la misma carpeta. Compara los dos valores en PowerShell antes de extraerlo. La firma de integridad identifica el adjunto preparado. Los archivos automáticos «Source code» de GitHub pueden tener otra compresión y otra huella.

~~~powershell
Get-FileHash -Algorithm SHA256 .\BI_ANALYST_WORKSTATION-v1.0.0.zip
(Get-Content -LiteralPath .\BI_ANALYST_WORKSTATION-v1.0.0.zip.sha256 -Raw).Split(' ')[0]
~~~

Conserva las rutas internas al descomprimir. El catálogo depende de la estructura de los bloques. El test del monitor y SQLite usan la biblioteca estándar y se pueden realizar independientemente del entorno de DuckDB.
