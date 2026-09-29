# Changelog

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
