# Procedencia, privacidad y derechos de uso

[Volver al proyecto](../README.md)

## Regla de distribución

Esta edición reúne código, muestras de ensayo y capturas del proyecto. Los ficheros se seleccionaron por inclusión explícita. Los archivos exportables de Macro Deck, su configuración de red, dispositivos, autoridades de confianza, preferencias de usuario, secretos, entornos, respaldos, registros completos y configuraciones de aplicaciones privadas se excluyeron del contenido. Los campos de cliente son identificadores ficticios del lote publicado. Los identificadores de ejecución del monitor se generan con la muestra. Los SQL del cierre son consultas de lectura sobre hechos sintéticos.

| Recurso | Tratamiento en v1.0.0 |
|---|---|
| Iconos de Macro Deck y packs de terceros | Excluidos. El acta de integridad del perfil no acredita derechos de redistribución de iconos. Quedan fuera el perfil, las imágenes del paquete y sus instaladores. |
| Capturas | Cuatro imágenes de la interfaz desarrollada para el proyecto. Proceden del monitor en DeX, la conciliación Parquet y el informe de cierre. No incluyen el escritorio, la barra de direcciones ni el panel de iconos de Macro Deck. |
| Tipografía, estilos y controles | Las páginas usan fuentes del sistema. No se incluyen binarios de fuentes ni bibliotecas visuales externas. Los signos de las tarjetas proceden de caracteres de texto y estilos locales. El diagrama se escribe en Markdown. |
| DuckDB | Dependencia externa fijada en el fichero de requisitos. En la distribución disponible para la revisión se comprobó el aviso de licencia MIT de Stichting DuckDB Foundation. No se incluyen ruedas ni bibliotecas compiladas. [Proyecto y licencia](https://github.com/duckdb/duckdb/blob/main/LICENSE). |
| Python y SQLite | Se usan los componentes del intérprete del lector. No se redistribuyen intérpretes ni DLL. [Python](https://docs.python.org/3/license.html) · [SQLite](https://sqlite.org/copyright.html). |
| CSV y Parquet | Muestra sintética propia cotejada íntegramente entre formatos. Parquet se distribuye como datos, sin ejecutables ni pares de metadatos de usuario. |
| SECURE_ETL_FRAMEWORK | [Referencia al origen](https://github.com/baco100sevilla/SECURE_ETL_FRAMEWORK). Se conservan cuatro consultas del proyecto de análisis y el informe sintético ya calculado. El repositorio de origen y su historia quedan fuera del paquete. |
| Fabricantes y productos | Samsung, DeX, Microsoft, Power BI, DuckDB y Macro Deck se nombran para explicar la compatibilidad. La edición no incluye sus logotipos, licencias comerciales, endpoints de clientes o perfiles de instalación. |

## Código propio y publicación

El titular **baco100sevilla** confirmó que dispone de los derechos o permisos para publicar el código, los datos sintéticos, la documentación, las cuatro capturas depuradas y las consultas del ejercicio de cierre bajo la [licencia MIT](../LICENSE). Se utiliza su alias público en el aviso de copyright. La confirmación del titular es la base de esta atribución.

La licencia se aplica a los materiales propios de esta edición. Los proyectos enlazados, marcas, motores y productos externos conservan sus propios términos. Consulta sus avisos antes de redistribuirlos. El enlace a SECURE_ETL_FRAMEWORK identifica la procedencia de la muestra de cierre y no transfiere su repositorio ni sus permisos a esta copia.

## Seguridad local

El monitor de ejemplo y el informe de cierre se leen de manera autónoma. Los accesos al catálogo derivan de una lista de operaciones. No hay un campo de SQL libre. El acceso del navegador se limita al bucle local. No desactives protecciones del equipo para la prueba. Si un explorador bloquea archivos locales, revisa la guía y abre el contenido solo desde una copia verificada.

Los registros de las sesiones que el lector genere, favoritos, ruedas, bases locales y CSV de salida deben permanecer en el PC. Las reglas de exclusión son una segunda barrera. La lista de contenidos de esta edición es la referencia para una publicación. Antes de crear un commit revisa los archivos que Git vaya a incluir.

### Verificación de dependencias

La licencia de la distribución DuckDB revisada atribuye el componente a Stichting DuckDB Foundation. El archivo de requisitos solo identifica la versión y la huella de la rueda ensayada. No se han distribuido DLL, ejecutables, extensiones ni archivos de la instalación. Las capturas son de las vistas propias. La toma de DeX del Monitor ETL conserva únicamente el área de la aplicación. La carpeta de imágenes no incluye los iconos que utiliza el panel de hardware.

La selección de esta edición descarta artefactos de procedencia o permiso de uso inciertos. El uso del nombre público del repositorio relacionado se limita a su enlace y su atribución. No se han reutilizado perfiles ni exportaciones demo de Macro Deck.
