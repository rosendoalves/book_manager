# Changelog

# Sprint 4

## [Ejercicio 1]
- Se agrega src/scrapy.cfg y SPIDER_MODULES, así el scraper se lanza con scrapy crawl cuspide -a threshold=10.
- CuspideSpider arma sus propios servicios cuando no se los inyectan y acepta threshold y database_url como argumentos.

## [Ejercicio 2]
- load_from_sql recorre TABLE_ORDER y busca el archivo de cada tabla, con FileNotFoundError si falta alguno.
- main carga la base vacía desde los archivos sql y solo los regenera desde los CSV si no existen.

## [Ejercicio 3]
- Se corrige USER_AGENT: identifica al bot con el nombre del proyecto en lugar de simular un navegador.

## [Ejercicio 4]
- Se corrige la comparación de precios: los libros con precio solo en dólares se convierten con la última cotización oficial.
- Se agrega DollarRateService.latest_official y WebPriceService la recibe desde build_services.

## [Ejercicio 6]
- Se corrige audited: si falla el guardado de la auditoría solo se muestra un aviso, sin tapar el error original ni fallar una operación ya realizada.

# Sprint 3

## [Ejercicio 7]
- Se agrega el menú "Precios web y auditoría" con las opciones Ejecutar scraping, Generar reporte y Ver historial de auditoría.
- Cada scraping se ejecuta en un proceso aparte (python -m book_manager.scraper), así se puede repetir en la misma sesión.
- El armado de repositorios y servicios pasa a build_services en main.py.
- Se actualiza el README en español con el proyecto completo.

## [Ejercicio 6]
- Se agrega el decorador audited, que registra cada operación de los servicios (altas, modificaciones, bajas, movimientos de stock, descarga de cotizaciones y exportaciones), incluso las que fallan.
- Se agrega la entidad Audit con su modelo (tabla audits), repositorio y servicio; guarda acción, fecha y detalles.
- Se agregan alias en español de la conexión, modelos, repositorios y servicios usados por la validación de la consigna.

## [Ejercicio 5]
- Se agrega export_report en WebPriceService, que genera un reporte en Excel con libro, precio interno, precio web, diferencia y fecha de extracción.
- Los reportes se guardan en la carpeta reportes y no se versionan.
- Se agrega openpyxl a requirements.txt.

## [Ejercicio 4]
- Se compara el precio web con el precio interno en pesos y se genera una alerta cuando la diferencia supera el porcentaje indicado.
- El porcentaje se recibe antes de cada ejecución del scraper en run_spider.
- Cada ejecución genera un CSV de alertas en exports/price_alerts_<fecha>.csv mediante PriceAlertPipeline.

## [Ejercicio 3]
- Se implementa CuspideSpider con Scrapy, que busca cada título del catálogo y toma los 10 primeros resultados.
- Obtiene precio, url de la imagen, formas de pago y descripción detallada.
- Se agregan BookLoader y los pipelines que filtran por catálogo y guardan los datos en la tabla web_prices.
- Se agrega scrapy a requirements.txt.

## [Ejercicio 2]
- Se agrega load_from_sql en migrations.py, que carga los datos en la base ejecutando los archivos .sql de migrations/sql.
- Recrea las tablas y ejecuta los archivos en el orden de su numeración dentro de una transacción: si una sentencia falla no se carga ninguna.
- Si la carpeta no tiene archivos .sql informa el error con FileNotFoundError.

## [Ejercicio 1]
- Se crea la rama Sprint_3 a partir de Sprint_2.
- Se agrega el paquete scraper con la estructura de Scrapy: settings.py, items.py, loaders.py, pipelines.py y el paquete spiders con cuspide.py.
- Se agrega la carpeta reportes para los reportes en Excel generados.

# Sprint 2

## [Ejercicio 8]
- Se agrega al menú de cotizaciones la opción para obtener las cotizaciones desde la API.
- Se agrega al menú de precios la lista de precios bimonetaria: cada libro en pesos y en la moneda elegida, usando la última cotización del tipo seleccionado para convertir entre pesos y dólares.
- Se agrega al menú de precios la exportación a CSV con una columna por cada moneda registrada; por defecto se guarda en exports/prices.csv.
- La lógica de conversión y exportación se implementa en PriceService (price_in, bimonetary_list y export_csv).
- Se agrega soporte para Supabase (PostgreSQL): DatabaseConnection lee DATABASE_URL y la contraseña DB_PASSWORD del .env (o de .env.local, que no se versiona); sin DATABASE_URL se sigue usando SQLite.
- Se agrega el driver psycopg a requirements.txt y un .env.example con las variables necesarias.
- Se simplifican los docstrings y comentarios del Sprint 2.
- Se actualiza el README al Sprint 2: objetivo, contexto, arquitectura, configuración de la base de datos, migración, API del dólar y ejecución.

## [Ejercicio 7]
- Se agrega fetch_rates en DollarRateService, que descarga las cotizaciones de la API del dólar y las registra en la base de datos.
- La URL de la API se lee de la variable API_URL del archivo .env mediante python-dotenv.
- Cada cotización se asocia a su tipo según la casa de la API; si el tipo no existe se crea, y si ya hay una cotización de ese tipo en la fecha se actualizan sus valores.
- La fecha se toma de la última actualización informada por la API, en hora argentina.
- Se agregan requests y python-dotenv a requirements.txt.
- Se versiona el archivo .env, que solo contiene la URL pública de la API, para que la aplicación funcione al clonar el repositorio.

## [Ejercicio 6]
- Los repositorios pasan a guardar los datos en la base de datos en lugar de los archivos CSV; sus interfaces no cambian, así que servicios y consola siguen igual.
- Se agrega DbTable, que ejecuta los INSERT, UPDATE y DELETE de cada tabla dentro de una transacción.
- Si la base rechaza una operación por una restricción, el error se informa como ValueError para que la consola lo muestre.
- main.py crea la conexión y las tablas, y si la base está vacía la carga con los CSV de precarga mediante la migración.

## [Ejercicio 5]
- Se implementa migrate_data, que lee los CSV del Sprint 1, recrea las tablas y carga los datos en la base dentro de una transacción.
- Durante la migración se genera un archivo .sql por tabla en migrations/sql con las sentencias INSERT, numerado según el orden de carga.
- Se puede ejecutar con python -m book_manager.migrations.migrations.
- Correcciones de la devolución del Sprint 1:
  - Se renombra el parámetro id a id_ en entidades y repositorios para no tapar la función id() de Python.
  - Los servicios validan que las entidades relacionadas estén registradas: editorial y género del libro, libro y moneda del precio, libro del stock y tipo de la cotización.
  - Se activan las claves foráneas en SQLite para que la base rechace relaciones inexistentes.

## [Ejercicio 4]
- Se crean los modelos ORM de las ocho tablas del sistema: genres, publishers, currencies, exchange_rate_types, books, prices, stocks y dollar_rates.
- Se definen claves foráneas y relaciones entre libros, editoriales, géneros, precios, monedas, stock y cotizaciones.
- Se agregan restricciones: ISBN y código de moneda únicos, un precio por libro y moneda, importes y cantidades no negativos, y venta mayor o igual a la compra.
- Se agrega la función create_tables para crear las tablas en la base de datos.

## [Ejercicio 3]
- Se implementa el context manager Transaction, que entrega una sesión y al salir confirma los cambios o los revierte si hubo un error.
- Se agrega DatabaseConnection.transaction() para abrir una transacción con un bloque with.

## [Ejercicio 2]
- Se implementa la clase DatabaseConnection, que crea el motor de SQLAlchemy y abre sesiones de trabajo.
- Por defecto usa un archivo SQLite dentro del paquete database; acepta cualquier URL de conexión.
- Se agrega SQLAlchemy a requirements.txt y se excluyen de git la base SQLite y las carpetas __pycache__.

## [Ejercicio 1]
- Se crea la rama Sprint_2 a partir de Sprint_1.
- Se agregan los paquetes database, models y migrations con sus módulos iniciales (connection.py, models.py y migrations.py).
- Se agrega la carpeta migrations/sql para los archivos .sql de la migración.
- Se agrega .gitignore para no versionar el archivo .env.

# Sprint 1

## [Ejercicio 7]
- Se implementa main.py como punto de entrada de la aplicación.
- Se inicializan los repositorios en orden de dependencias, se conectan con sus servicios y se lanza la consola.
- Se permite elegir el directorio de datos y crear CSV de precarga faltantes sin sobrescribir los existentes.
- Se traducen al inglés los identificadores del código, los nombres de los archivos CSV y sus encabezados (por ejemplo, EntidadBase pasa a ser BaseEntity y libros.csv pasa a ser books.csv). Los mensajes de la consola, los docstrings y los comentarios siguen en español.
- Se agregan reglas a los servicios: no se puede eliminar un registro que otro usa, el código de moneda es único y un libro tiene un solo precio por moneda.
- Al modificar un registro se actualiza el objeto existente, para que las entidades que lo referencian vean el cambio.
- Se divide la consola en una clase de menú por entidad y se agrega la cotización de un libro en pesos.
- Se eliminan métodos que no se usaban y se simplifican validaciones.

## [Ejercicio 6]
- Se implementa una interfaz interactiva de consola con menús CRUD para las ocho entidades.
- Se agregan formularios para crear y modificar registros, incluyendo la selección de relaciones entre libros, editoriales, géneros, precios y monedas.
- Se gestionan Stock por libro y CotizacionDolar por tipo y fecha.

## [Ejercicio 5]
- Se reemplazan los libros ficticios por productos, ISBN, editoriales, categorías y precios observados en [Cúspide](https://cuspide.com/100-mas-vendidos) el 2026-09-28.
- Se cargan los precios ARS y las equivalencias U$s publicadas por Cúspide; el stock 1/0 representa disponibilidad visible, no unidades exactas.
- Se registran diez cotizaciones capturadas el 2026-09-28 desde [DolarAPI](https://dolarapi.com/v1/dolares), [BNA](https://www.bna.com.ar/Personas) y [Bluelytics](https://api.bluelytics.com.ar/v2/latest), con su fuente en la descripción del tipo.
- Se conservan diez monedas de referencia para el sistema; las fichas de Cúspide usan ARS y USD.

## [Ejercicio 4]
- Se implementa una capa de servicios para coordinar la lógica de negocio con los repositorios.
- Se centralizan las operaciones CRUD comunes y se agregan servicios específicos para cada entidad.
- Se valida la unicidad del ISBN y se incorporan operaciones de ingreso y retiro de stock.
- Se agregan consultas y actualización de valores para el histórico de cotizaciones.

## [Ejercicio 3]
- Se agregan interfaces de repositorio para entidades con claves naturales.
- Se implementa la lectura y escritura de archivos CSV.
- Se crea un repositorio genérico con operaciones CRUD.
- Se implementan repositorios para todas las entidades y se resuelven sus relaciones.

## [Ejercicio 2]
- Se crea la clase base abstracta EntidadBase.
- Se definen Genero, Editorial, Moneda, TipoCotizacion, Libro, Precio, Stock y CotizacionDolar.
- Se encapsulan los atributos con propiedades, validaciones y relaciones entre objetos.

## [Ejercicio 1]
- Se crea la rama Sprint_1 y la estructura inicial del proyecto.
- Se agregan README.md, CHANGELOG.md y requirements.txt.
