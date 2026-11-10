# Book Manager

Trabajo práctico integrador: sistema de gestión de inventario para una librería.

## Objetivo

Aplicar los conocimientos de programación orientada a objetos y persistencia de datos en un sistema de gestión de inventario de libros, con base de datos relacional, consumo de una API externa y obtención de datos de la web para comparar los precios propios con los de un competidor.

## Introducción y contexto

Una librería que vende al público necesita modernizar su sistema de gestión de inventario. Como los costos de importación de los libros fluctúan, el sistema maneja precios en distintas monedas y sigue de cerca la cotización del dólar. Además, para competir de forma más informada, obtiene los precios de [Cúspide](https://cuspide.com/), una librería con venta online.

El sistema es una aplicación de consola (CLI) en Python que:

- Gestiona libros, géneros, editoriales, monedas, precios, stock y cotizaciones con CRUD completo.
- Guarda los datos en una base relacional mediante el ORM [SQLAlchemy](https://www.sqlalchemy.org/), con migración desde CSV y carga desde archivos `.sql`.
- Descarga las cotizaciones del dólar desde [DolarAPI](https://dolarapi.com/v1/dolares).
- Obtiene de Cúspide, con [Scrapy](https://scrapy.org/), el precio, la imagen, las formas de pago y la descripción de los libros del catálogo.
- Genera alertas en CSV cuando el precio web difiere del interno más que un porcentaje ingresado por el usuario, y un reporte en Excel con ambos precios.
- Audita todas las operaciones mediante un decorador.

### Entidades

| Entidad | Tabla | Descripción |
|---|---|---|
| `Book` | `books` | Título del catálogo: ISBN, título, autor, año de publicación, editorial y género. |
| `Genre` | `genres` | Categoría literaria a la que pertenece un libro. |
| `Publisher` | `publishers` | Editorial o distribuidora que provee los libros. |
| `Currency` | `currencies` | Moneda en la que se expresa un precio (ARS, USD, etc.). |
| `ExchangeRateType` | `exchange_rate_types` | Tipo de cotización del dólar (Oficial, Blue, MEP, etc.). |
| `Price` | `prices` | Precio interno de un libro en una moneda. |
| `Stock` | `stocks` | Cantidad disponible de cada libro. |
| `DollarRate` | `dollar_rates` | Historial de cotizaciones por tipo y fecha. |
| `WebPrice` | `web_prices` | Datos de un libro obtenidos de Cúspide: precio en pesos y en dólares, imagen, formas de pago, descripción y fecha de extracción. |
| `Audit` | `audits` | Registro de una operación del sistema: acción, fecha y detalles. |

## Arquitectura

```
book_manager/
├── src/book_manager/
│   ├── database/connection.py        # DatabaseConnection y el context manager Transaction
│   ├── entities/entities.py          # Entidades con encapsulamiento y validaciones
│   ├── models/models.py              # Tablas ORM con tipos, claves, restricciones y relaciones
│   ├── preload_data/preload_data.py  # Datos de precarga (al menos 10 por entidad)
│   ├── repositories/repositories.py  # Persistencia en la base con CRUD completo
│   ├── services/services.py          # Reglas de negocio, API del dólar, alertas, reportes y auditoría
│   ├── scraper/                      # Scraper de Cúspide con Scrapy
│   │   ├── spiders/cuspide.py        # CuspideSpider
│   │   ├── items.py                  # BookItem
│   │   ├── loaders.py                # BookLoader: limpieza y conversión de datos
│   │   ├── pipelines.py              # Filtro por catálogo, guardado y alertas
│   │   └── settings.py               # Configuración de Scrapy
│   ├── migrations/
│   │   ├── csv/                      # CSV del Sprint 1 (origen de la migración)
│   │   ├── sql/                      # Sentencias INSERT generadas, un archivo por tabla
│   │   └── migrations.py             # migrate_data y load_from_sql
│   ├── reportes/                     # Reportes en Excel generados
│   ├── ui/console.py                 # Menús de consola
│   └── main.py                       # Punto de entrada: conecta las capas y ejecuta la consola
├── .env                              # API_URL y DATABASE_URL (sin secretos)
├── .env.example                      # Plantilla con todas las variables
├── CHANGELOG.md
└── requirements.txt
```

Cada capa depende solo de la de abajo: la consola usa los servicios, los servicios usan los repositorios y los repositorios convierten las filas de las tablas en entidades. Las entidades conservan sus validaciones; los modelos solo describen cómo se guardan los datos.

El código, los identificadores y los encabezados de los CSV están en inglés; los mensajes, menús y docstrings, en español. Para la validación de la consigna, la conexión, los modelos, los repositorios y los servicios también se pueden importar con su nombre en español (`ConexionDB`, `LibroModel`, `RepositorioLibro`, `ServicioAuditoria`, etc.).

Reglas de negocio:

- Los registros relacionados deben existir: la editorial y el género de un libro, el libro y la moneda de un precio, el libro de un stock o de un precio web y el tipo de una cotización. La base aplica la misma regla con claves foráneas.
- No se puede eliminar un registro que otro usa (por ejemplo, una editorial con libros o un libro con precios, stock o precios web).
- El ISBN y el código de moneda son únicos, y un libro tiene como máximo un precio por moneda.
- Al editar un registro se modifica el objeto existente, así todas las entidades que lo referencian ven el cambio.
- Los importes y cantidades nunca son negativos, y el valor de venta de una cotización nunca es menor que el de compra.

## Base de datos

`DatabaseConnection` elige la base en este orden:

1. La URL recibida como argumento.
2. La variable `DATABASE_URL` del `.env`. Para [Supabase](https://supabase.com/) se usa la `DIRECT_URL` de **Connect → ORM**, conservando el texto `[YOUR-PASSWORD]`, que se reemplaza por `DB_PASSWORD`.
3. Un archivo SQLite local, `src/book_manager/database/book_manager.db`, cuando `DATABASE_URL` está vacía.

La contraseña se lee de `DB_PASSWORD`, definida en el `.env` o en `.env.local`, que git ignora y tiene prioridad.

Cada escritura se ejecuta dentro de una transacción: los cambios se confirman al terminar el bloque y se revierten si ocurre un error.

### Migración y carga desde SQL

`migrate_data(csv_dir, sql_dir)` recrea las tablas, carga los CSV en orden de dependencias y genera un archivo `.sql` por tabla con sus `INSERT`:

```bash
cd src
python -m book_manager.migrations.migrations
```

`load_from_sql(sql_dir)` hace el camino inverso: recrea las tablas y ejecuta el archivo `.sql` de cada tabla siguiendo el orden de `TABLE_ORDER` (no el del nombre de archivo), dentro de una transacción. Si falta el archivo de alguna tabla, lanza `FileNotFoundError` con el nombre de la tabla antes de tocar la base. `main` usa esta función para cargar una base vacía; si los `.sql` no existen, los regenera desde los CSV de precarga y luego los carga.

### API del dólar

La opción **Cotizaciones del dólar → Obtener cotizaciones por API** llama a `DollarRateService.fetch_rates`, que descarga las cotizaciones de `API_URL` y las guarda. Cada cotización se asocia a su tipo según la casa de la API (`oficial`, `blue`, etc.); si ya existe una de ese tipo en la fecha, se actualizan sus valores.

## Scraping de Cúspide

`CuspideSpider` busca en Cúspide cada título del catálogo y sigue solo los 10 primeros resultados de cada búsqueda. De cada producto obtiene:

- Precio en pesos y en dólares (si el libro no tiene stock, el precio se toma de los datos estructurados JSON-LD de la página).
- URL de la imagen.
- Formas de pago y precio.
- Descripción detallada: sinopsis y especificaciones (editorial, páginas, fecha de publicación, idioma, etc.).

`BookLoader` limpia los textos y convierte los precios con formato argentino (`$ 48.999,00`) a números. Los pipelines trabajan en este orden:

1. `CatalogFilterPipeline` descarta los productos cuyo ISBN no está en el catálogo, los que no tienen precio y los repetidos.
2. `WebPricePipeline` guarda cada libro como un `WebPrice` con su fecha de extracción.
3. `PriceAlertPipeline` compara el precio web con el precio interno en pesos (convertido si estaba en dólares) y, al terminar, genera el CSV de alertas.

El scraper respeta el `robots.txt` del sitio y espera un segundo entre pedidos. Cada ejecución corre en un proceso aparte (`python -m book_manager.scraper`), porque el reactor de Twisted que usa Scrapy solo puede iniciarse una vez por proceso; así se puede ejecutar varias veces desde el mismo menú.

El scraper es un proyecto Scrapy completo (`src/scrapy.cfg`), por lo que también se puede lanzar directamente con el comando de Scrapy. En ese caso el spider se conecta a la base por su cuenta (con `-a database_url=...` se indica otra, y con `-a threshold=...` el porcentaje, 10 por defecto):

```bash
cd src
scrapy crawl cuspide -a threshold=10
```

El `USER_AGENT` identifica al bot con el nombre del proyecto (`book_manager (+https://github.com/rosendoalves/book_manager)`) en lugar de hacerse pasar por un navegador.

### Alertas de precio

Antes de cada ejecución el usuario ingresa un porcentaje. Se genera una alerta por cada libro cuyo precio web difiere del interno en más de ese porcentaje, más caro o más barato. El precio interno se toma en pesos; si el libro solo tiene precio en dólares, se convierte con el valor de venta de la última cotización oficial (tipos cuyo nombre empieza con "Oficial"). Si no hay cotización oficial, esos libros se omiten. Cada ejecución deja su archivo en `src/book_manager/exports/price_alerts_<fecha_hora>.csv` con libro, ISBN, precio interno, precio web, diferencia en pesos y en porcentaje, URL y fecha de extracción. El archivo se genera aunque no haya alertas.

## Auditoría

El decorador `audited` registra en la tabla `audits` cada operación de los servicios: altas, modificaciones y bajas de todas las entidades, movimientos de stock, descarga de cotizaciones, scraping, exportaciones, alertas y reportes. Cada registro guarda la acción (por ejemplo, "Crear libro"), la fecha y los detalles. Si la operación falla, también se registra, con el error en los detalles. Las consultas no se auditan. Si no se puede guardar la auditoría, solo se muestra un aviso: la operación no se informa como fallida ni se tapa su error original.

## Reportes

- **Lista de precios bimonetaria** (menú Precios): cada libro en pesos y en la moneda elegida, convirtiendo con la última cotización del tipo seleccionado cuando falta un precio.
- **Exportar precios a CSV** (menú Precios): una fila por libro y una columna por moneda, en `src/book_manager/exports/prices.csv`.
- **Cotizar un libro en pesos** (menú Precios): el precio en USD de un libro con la última cotización del tipo elegido.
- **Reporte de precios web en Excel**: libro, precio interno, precio web, diferencia y fecha de extracción, en `src/book_manager/reportes/web_price_report_<fecha_hora>.xlsx`.

Los archivos generados en `exports/` y `reportes/` no se versionan.

## Menú principal

```
=== BOOK MANAGER ===
1. Géneros
2. Editoriales
3. Monedas
4. Tipos de cotización
5. Libros
6. Precios
7. Stock
8. Cotizaciones del dólar
9. Precios web y auditoría
0. Salir
```

Las opciones 1 a 8 tienen el CRUD completo (listar, crear, modificar y eliminar) más sus operaciones propias. La opción **9. Precios web y auditoría** incluye:

- **Ejecutar scraping:** pide el porcentaje de diferencia, ejecuta el scraper sobre todo el catálogo (tarda unos minutos) e informa cuántos precios web se guardaron y dónde quedó el CSV de alertas.
- **Generar reporte:** genera el reporte de precios web en Excel.
- **Ver historial de auditoría:** muestra las operaciones registradas, de la más reciente a la más antigua.

## Ejecución

Instalar las dependencias:

```bash
pip install -r requirements.txt
```

Desde una terminal local:

```bash
cd src
python -m book_manager.main
```

Desde Google Colab, después de clonar el repositorio:

```python
%cd /content/book_manager/src
from book_manager.main import main
main(import_default_data=False)
```

La `DATABASE_URL` del `.env` apunta a Supabase, donde los datos ya están cargados. Con `import_default_data=True` (valor por defecto), `main` carga los datos de precarga solo cuando la base está vacía, ejecutando los archivos `.sql` de `src/book_manager/migrations/sql` con `load_from_sql`; nunca reemplaza datos existentes. Si esos archivos faltan, se regeneran desde los CSV de `migrations/csv`.

## Datos de precarga

Los libros, editoriales, categorías y precios se tomaron de los [100 más vendidos de Cúspide](https://cuspide.com/100-mas-vendidos) el 28/09/2026; los títulos, autores y nombres de categorías se conservan tal como se publicaron. Las cotizaciones se tomaron el mismo día de DolarAPI, BNA y Bluelytics, y cada tipo de cotización indica su fuente en la descripción. El stock 1/0 representa la disponibilidad que muestra el sitio, no unidades exactas.

## Changelog

Los cambios de cada ejercicio están en [CHANGELOG.md](CHANGELOG.md).
