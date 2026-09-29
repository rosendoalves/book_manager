# Changelog

## [Ejercicio 6]
- Se implementa una interfaz interactiva de consola con menus CRUD para las ocho entidades.
- Se agregan formularios para crear y modificar registros, incluyendo la seleccion de relaciones entre libros, editoriales, generos, precios y monedas.
- Se gestionan Stock por libro y CotizacionDolar por tipo y fecha.

## [Ejercicio 5]
- Se reemplazan los libros ficticios por productos, ISBN, editoriales, categorias y precios observados en [Cuspide](https://cuspide.com/100-mas-vendidos) el 2026-09-28.
- Se cargan los precios ARS y las equivalencias U$s publicadas por Cuspide; el stock 1/0 representa disponibilidad visible, no unidades exactas.
- Se registran diez cotizaciones capturadas el 2026-09-28 desde [DolarAPI](https://dolarapi.com/v1/dolares), [BNA](https://www.bna.com.ar/Personas) y [Bluelytics](https://api.bluelytics.com.ar/v2/latest), con su fuente en la descripcion del tipo.
- Se conservan diez monedas de referencia para el sistema; las fichas de Cuspide usan ARS y USD.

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
