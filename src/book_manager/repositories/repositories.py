"""Repositorios que persisten las entidades en la base de datos."""

import abc
import datetime
from typing import Any, Generic, Optional, TypeVar

from sqlalchemy import Table, delete, insert, select, update
from sqlalchemy.exc import IntegrityError

from book_manager.database.connection import DatabaseConnection
from book_manager.entities.entities import (
    Audit,
    BaseEntity,
    Book,
    Currency,
    DollarRate,
    ExchangeRateType,
    Genre,
    Price,
    Publisher,
    Stock,
    WebPrice,
)
from book_manager.models.models import (
    AuditModel,
    Base,
    BookModel,
    CurrencyModel,
    DollarRateModel,
    ExchangeRateTypeModel,
    GenreModel,
    PriceModel,
    PublisherModel,
    StockModel,
    WebPriceModel,
)

T = TypeVar("T", bound=BaseEntity)


class IRepository(abc.ABC, Generic[T]):
    """Interfaz para repositorios de entidades con operaciones CRUD básicas."""

    @abc.abstractmethod
    def create(self, entity: T) -> T:
        """Crea una nueva entidad en el repositorio.

        Args:
            entity (T): La entidad a crear.

        Returns:
            T: La entidad creada.

        Raises:
            ValueError: Si ya existe una entidad con el mismo ID.
        """

    @abc.abstractmethod
    def read_by_id(self, id_: int) -> Optional[T]:
        """Lee una entidad del repositorio por su ID.

        Args:
            id_ (int): El ID de la entidad a leer.

        Returns:
            Optional[T]: La entidad si se encuentra, None en caso contrario.
        """

    @abc.abstractmethod
    def read_all(self) -> list[T]:
        """Lee todas las entidades del repositorio.

        Returns:
            list[T]: Una lista de todas las entidades.
        """

    @abc.abstractmethod
    def update(self, entity: T) -> T:
        """Actualiza una entidad existente en el repositorio.

        Args:
            entity (T): La entidad a actualizar (debe tener un ID existente).

        Returns:
            T: La entidad actualizada.

        Raises:
            ValueError: Si no se encuentra la entidad para actualizar.
        """

    @abc.abstractmethod
    def delete(self, id_: int) -> bool:
        """Elimina una entidad del repositorio por su ID.

        Args:
            id_ (int): El ID de la entidad a eliminar.

        Returns:
            bool: True si la entidad fue eliminada, False si no se encontró.
        """

    @abc.abstractmethod
    def reload(self) -> None:
        """Vuelve a leer los datos guardados para ver cambios externos."""


class IStockRepository(abc.ABC):
    """Interfaz para repositorios del tipo Stock."""

    @abc.abstractmethod
    def create(self, stock: Stock) -> Stock:
        """Crea un nuevo registro de stock.

        Args:
            stock (Stock): El objeto Stock a crear.

        Returns:
            Stock: El objeto Stock creado.

        Raises:
            ValueError: Si ya existe un registro de stock para el libro.
        """

    @abc.abstractmethod
    def read_by_book(self, book_id: int) -> Optional[Stock]:
        """Lee un registro de stock por ID de libro.

        Args:
            book_id (int): El ID del libro asociado al stock.

        Returns:
            Optional[Stock]: El stock si se encuentra, None en caso contrario.
        """

    @abc.abstractmethod
    def read_all(self) -> list[Stock]:
        """Lee todos los registros de stock.

        Returns:
            list[Stock]: Una lista con todo el stock.
        """

    @abc.abstractmethod
    def update(self, stock: Stock) -> Stock:
        """Actualiza un registro de stock existente.

        Args:
            stock (Stock): El stock a actualizar (con un book_id existente).

        Returns:
            Stock: El objeto Stock actualizado.

        Raises:
            ValueError: Si no se encuentra el stock para actualizar.
        """

    @abc.abstractmethod
    def delete(self, book_id: int) -> bool:
        """Elimina un registro de stock por ID de libro.

        Args:
            book_id (int): El ID del libro asociado al stock a eliminar.

        Returns:
            bool: True si el stock fue eliminado, False si no se encontró.
        """


class IDollarRateRepository(abc.ABC):
    """Interfaz para repositorios del tipo DollarRate."""

    @abc.abstractmethod
    def create(self, rate: DollarRate) -> DollarRate:
        """Crea una nueva cotización del dólar.

        Args:
            rate (DollarRate): La cotización a crear.

        Returns:
            DollarRate: La cotización creada.

        Raises:
            ValueError: Si ya existe una cotización para el tipo y la fecha.
        """

    @abc.abstractmethod
    def read_by_type_and_date(
        self, rate_type_id: int, date: datetime.date
    ) -> Optional[DollarRate]:
        """Lee una cotización del dólar por tipo y fecha.

        Args:
            rate_type_id (int): El ID del tipo de cotización.
            date (datetime.date): La fecha de la cotización.

        Returns:
            Optional[DollarRate]: La cotización o None si no existe.
        """

    @abc.abstractmethod
    def read_history_by_type(self, rate_type_id: int) -> list[DollarRate]:
        """Lee el histórico de cotizaciones para un tipo específico.

        Args:
            rate_type_id (int): El ID del tipo de cotización.

        Returns:
            list[DollarRate]: Las cotizaciones del tipo, por fecha.
        """

    @abc.abstractmethod
    def read_all(self) -> list[DollarRate]:
        """Lee todas las cotizaciones.

        Returns:
            list[DollarRate]: Todas las cotizaciones registradas.
        """

    @abc.abstractmethod
    def update(self, rate: DollarRate) -> DollarRate:
        """Actualiza una cotización del dólar existente.

        Args:
            rate (DollarRate): La cotización a actualizar.

        Returns:
            DollarRate: La cotización actualizada.
        """

    @abc.abstractmethod
    def delete(self, rate_type_id: int, date: datetime.date) -> bool:
        """Elimina una cotización del dólar por tipo y fecha.

        Args:
            rate_type_id (int): El ID del tipo de cotización.
            date (datetime.date): La fecha de la cotización a eliminar.

        Returns:
            bool: True si la cotización fue eliminada, False si no existía.
        """


class DbTable:
    """Ejecuta las sentencias SQL sobre la tabla de un modelo."""

    def __init__(
        self, connection: DatabaseConnection, model: type[Base]
    ) -> None:
        """Guarda la conexión y la tabla del modelo.

        Args:
            connection (DatabaseConnection): Conexión a la base de datos.
            model (type[Base]): Modelo ORM de la tabla.
        """
        self.__connection: DatabaseConnection = connection
        self.__table: Table = model.__table__
        self.__key_columns: list[str] = [
            column.name for column in self.__table.primary_key.columns
        ]

    def read(self) -> list[dict[str, Any]]:
        """Devuelve todas las filas de la tabla, ordenadas por clave."""
        statement = select(self.__table).order_by(
            *self.__table.primary_key.columns
        )
        with self.__connection.transaction() as session:
            return [dict(row) for row in session.execute(statement).mappings()]

    def insert(self, values: dict[str, Any]) -> None:
        """Inserta una fila.

        Args:
            values (dict[str, Any]): Valores de cada columna.
        """
        self.__execute(insert(self.__table).values(**values))

    def update(self, values: dict[str, Any]) -> None:
        """Actualiza la fila con la misma clave primaria.

        Args:
            values (dict[str, Any]): Valores de cada columna, con la clave.
        """
        statement = (
            update(self.__table)
            .where(*self.__where(values))
            .values(**values)
        )
        self.__execute(statement)

    def delete(self, keys: dict[str, Any]) -> bool:
        """Elimina la fila con esa clave primaria.

        Args:
            keys (dict[str, Any]): Valores de la clave primaria.

        Returns:
            bool: True si se eliminó una fila.
        """
        statement = delete(self.__table).where(*self.__where(keys))
        return self.__execute(statement) > 0

    def __where(self, values: dict[str, Any]) -> list[Any]:
        """Arma el WHERE que identifica una fila por su clave."""
        return [
            self.__table.columns[name] == values[name]
            for name in self.__key_columns
        ]

    def __execute(self, statement: Any) -> int:
        """Ejecuta una sentencia en una transacción.

        Args:
            statement (Any): Sentencia INSERT, UPDATE o DELETE.

        Returns:
            int: Cantidad de filas afectadas.

        Raises:
            ValueError: Si la base rechaza la operación por una restricción.
        """
        try:
            with self.__connection.transaction() as session:
                return session.execute(statement).rowcount
        except IntegrityError as error:
            raise ValueError(
                f"La base de datos rechazó la operación: {error.orig}"
            ) from error


def _get_related(repository: IRepository[T], id_: int, name: str) -> T:
    """Busca una entidad relacionada por ID y falla si no existe.

    Args:
        repository (IRepository[T]): Repositorio donde buscar.
        id_ (int): ID de la entidad relacionada.
        name (str): Nombre de la entidad, usado en el mensaje de error.

    Returns:
        T: La entidad encontrada.

    Raises:
        ValueError: Si no existe una entidad con ese ID.
    """
    entity = repository.read_by_id(id_)
    if entity is None:
        raise ValueError(f"No existe {name} con ID {id_}.")
    return entity


class DbRepository(IRepository[T]):
    """Repositorio genérico que guarda las entidades en la base de datos.

    Lee la tabla al crearse y escribe cada cambio en la base. Guarda un
    solo objeto por registro, así las referencias ven los datos actuales.
    """

    # Modelo ORM de la tabla; cada subclase define el suyo.
    MODEL: type[Base] = Base

    def __init__(self, connection: DatabaseConnection) -> None:
        """Carga las entidades guardadas en la tabla.

        Args:
            connection (DatabaseConnection): Conexión a la base de datos.
        """
        self.__table: DbTable = DbTable(connection, self.MODEL)
        self.__entities: dict[int, T] = {}
        self.reload()

    def reload(self) -> None:
        """Vuelve a leer la tabla y actualiza los datos en memoria.

        Sirve para ver lo que escribió otro proceso (por ejemplo, el
        scraper). Si un registro ya estaba cargado se conserva el mismo
        objeto, actualizado con los datos nuevos, para no romper las
        referencias que otras entidades tengan hacia él. Los registros que
        ya no están en la tabla se descartan.
        """
        current: dict[int, T] = {}
        for row in self.__table.read():
            entity = self._from_row(row)
            known = self.__entities.get(entity.id)
            if known is None:
                current[entity.id] = entity
            else:
                known.update_from(entity)
                current[entity.id] = known
        self.__entities = current

    @abc.abstractmethod
    def _from_row(self, row: dict[str, Any]) -> T:
        """Construye una entidad a partir de una fila.

        Args:
            row (dict[str, Any]): Fila leída de la tabla.

        Returns:
            T: La entidad construida.
        """

    def create(self, entity: T) -> T:
        """Inserta la entidad si su ID no existe."""
        if entity.id in self.__entities:
            raise ValueError(f"Ya existe un registro con ID {entity.id}.")
        self.__table.insert(entity.to_dict())
        self.__entities[entity.id] = entity
        return entity

    def read_by_id(self, id_: int) -> Optional[T]:
        """Devuelve la entidad con ese ID o None."""
        return self.__entities.get(id_)

    def read_all(self) -> list[T]:
        """Devuelve todas las entidades ordenadas por ID."""
        return [self.__entities[key] for key in sorted(self.__entities)]

    def update(self, entity: T) -> T:
        """Actualiza en la base la fila de la entidad con el mismo ID."""
        if entity.id not in self.__entities:
            raise ValueError(f"No existe un registro con ID {entity.id}.")
        self.__table.update(entity.to_dict())
        self.__entities[entity.id] = entity
        return entity

    def delete(self, id_: int) -> bool:
        """Elimina de la base la fila con ese ID."""
        if id_ not in self.__entities:
            return False
        self.__table.delete({"id": id_})
        del self.__entities[id_]
        return True


class GenreRepository(DbRepository[Genre]):
    """Persistencia de géneros."""

    MODEL = GenreModel

    def _from_row(self, row: dict[str, Any]) -> Genre:
        """Construye un Genre desde una fila de la tabla."""
        return Genre(row["id"], row["name"], row["description"])


class PublisherRepository(DbRepository[Publisher]):
    """Persistencia de editoriales."""

    MODEL = PublisherModel

    def _from_row(self, row: dict[str, Any]) -> Publisher:
        """Construye un Publisher desde una fila de la tabla."""
        return Publisher(
            row["id"], row["name"], row["country"], row["contact"]
        )


class CurrencyRepository(DbRepository[Currency]):
    """Persistencia de monedas."""

    MODEL = CurrencyModel

    def _from_row(self, row: dict[str, Any]) -> Currency:
        """Construye un Currency desde una fila de la tabla."""
        return Currency(row["id"], row["code"], row["name"], row["symbol"])


class ExchangeRateTypeRepository(DbRepository[ExchangeRateType]):
    """Persistencia de tipos de cotización."""

    MODEL = ExchangeRateTypeModel

    def _from_row(self, row: dict[str, Any]) -> ExchangeRateType:
        """Construye un ExchangeRateType desde una fila de la tabla."""
        return ExchangeRateType(row["id"], row["name"], row["description"])


class BookRepository(DbRepository[Book]):
    """Persistencia de libros, resolviendo su editorial y su género."""

    MODEL = BookModel

    def __init__(
        self,
        connection: DatabaseConnection,
        publisher_repository: IRepository[Publisher],
        genre_repository: IRepository[Genre],
    ) -> None:
        """Recibe los repositorios necesarios para armar las relaciones.

        Args:
            connection (DatabaseConnection): Conexión a la base de datos.
            publisher_repository (IRepository[Publisher]): Editoriales.
            genre_repository (IRepository[Genre]): Géneros.
        """
        self.__publishers: IRepository[Publisher] = publisher_repository
        self.__genres: IRepository[Genre] = genre_repository
        super().__init__(connection)

    def _from_row(self, row: dict[str, Any]) -> Book:
        """Construye un Book desde una fila de la tabla."""
        return Book(
            row["id"],
            row["isbn"],
            row["title"],
            row["author"],
            row["publication_year"],
            _get_related(self.__publishers, row["publisher_id"], "editorial"),
            _get_related(self.__genres, row["genre_id"], "género"),
        )


class PriceRepository(DbRepository[Price]):
    """Persistencia de precios, resolviendo su libro y su moneda."""

    MODEL = PriceModel

    def __init__(
        self,
        connection: DatabaseConnection,
        book_repository: IRepository[Book],
        currency_repository: IRepository[Currency],
    ) -> None:
        """Recibe los repositorios necesarios para armar las relaciones.

        Args:
            connection (DatabaseConnection): Conexión a la base de datos.
            book_repository (IRepository[Book]): Libros.
            currency_repository (IRepository[Currency]): Monedas.
        """
        self.__books: IRepository[Book] = book_repository
        self.__currencies: IRepository[Currency] = currency_repository
        super().__init__(connection)

    def _from_row(self, row: dict[str, Any]) -> Price:
        """Construye un Price desde una fila de la tabla."""
        return Price(
            row["id"],
            _get_related(self.__books, row["book_id"], "libro"),
            _get_related(self.__currencies, row["currency_id"], "moneda"),
            row["amount"],
        )


class WebPriceRepository(DbRepository[WebPrice]):
    """Persistencia de los datos extraídos de la web, con su libro."""

    MODEL = WebPriceModel

    def __init__(
        self,
        connection: DatabaseConnection,
        book_repository: IRepository[Book],
    ) -> None:
        """Recibe el repositorio necesario para armar la relación.

        Args:
            connection (DatabaseConnection): Conexión a la base de datos.
            book_repository (IRepository[Book]): Libros.
        """
        self.__books: IRepository[Book] = book_repository
        super().__init__(connection)

    def _from_row(self, row: dict[str, Any]) -> WebPrice:
        """Construye un WebPrice desde una fila de la tabla."""
        return WebPrice(
            row["id"],
            _get_related(self.__books, row["book_id"], "libro"),
            row["price"],
            row["price_usd"],
            row["image_url"],
            row["payment_methods"],
            row["description"],
            row["url"],
            row["extracted_at"],
        )


class AuditRepository(DbRepository[Audit]):
    """Persistencia de los registros de auditoría."""

    MODEL = AuditModel

    def _from_row(self, row: dict[str, Any]) -> Audit:
        """Construye un Audit desde una fila de la tabla."""
        return Audit(
            row["id"], row["action"], row["date"], row["details"]
        )


class StockRepository(IStockRepository):
    """Persistencia del stock, identificado por el ID del libro."""

    def __init__(
        self,
        connection: DatabaseConnection,
        book_repository: IRepository[Book],
    ) -> None:
        """Carga el stock guardado resolviendo cada libro.

        Args:
            connection (DatabaseConnection): Conexión a la base de datos.
            book_repository (IRepository[Book]): Libros.
        """
        self.__table: DbTable = DbTable(connection, StockModel)
        self.__stocks: dict[int, Stock] = {}
        for row in self.__table.read():
            book = _get_related(book_repository, row["book_id"], "libro")
            self.__stocks[book.id] = Stock(book, row["quantity"])

    def create(self, stock: Stock) -> Stock:
        """Inserta el stock de un libro si todavía no tiene uno."""
        if stock.book_id in self.__stocks:
            raise ValueError(
                f"El libro con ID {stock.book_id} ya tiene stock."
            )
        self.__table.insert(stock.to_dict())
        self.__stocks[stock.book_id] = stock
        return stock

    def read_by_book(self, book_id: int) -> Optional[Stock]:
        """Devuelve el stock del libro o None."""
        return self.__stocks.get(book_id)

    def read_all(self) -> list[Stock]:
        """Devuelve todo el stock ordenado por ID de libro."""
        return [self.__stocks[key] for key in sorted(self.__stocks)]

    def update(self, stock: Stock) -> Stock:
        """Actualiza en la base el stock existente del libro."""
        if stock.book_id not in self.__stocks:
            raise ValueError(
                f"No hay stock para el libro con ID {stock.book_id}."
            )
        self.__table.update(stock.to_dict())
        self.__stocks[stock.book_id] = stock
        return stock

    def delete(self, book_id: int) -> bool:
        """Elimina de la base el stock del libro."""
        if book_id not in self.__stocks:
            return False
        self.__table.delete({"book_id": book_id})
        del self.__stocks[book_id]
        return True


class DollarRateRepository(IDollarRateRepository):
    """Persistencia del histórico de cotizaciones, por tipo y fecha."""

    def __init__(
        self,
        connection: DatabaseConnection,
        type_repository: IRepository[ExchangeRateType],
    ) -> None:
        """Carga las cotizaciones guardadas resolviendo cada tipo.

        Args:
            connection (DatabaseConnection): Conexión a la base de datos.
            type_repository (IRepository[ExchangeRateType]): Tipos.
        """
        self.__table: DbTable = DbTable(connection, DollarRateModel)
        self.__rates: dict[tuple[int, datetime.date], DollarRate] = {}
        for row in self.__table.read():
            rate_type = _get_related(
                type_repository, row["rate_type_id"], "tipo de cotización"
            )
            rate = DollarRate(rate_type, row["date"], row["buy"], row["sell"])
            self.__rates[(rate.rate_type_id, rate.date)] = rate

    @staticmethod
    def __to_values(rate: DollarRate) -> dict[str, Any]:
        """Devuelve los valores de la fila, con la fecha como date."""
        values = rate.to_dict()
        values["date"] = rate.date
        return values

    def create(self, rate: DollarRate) -> DollarRate:
        """Inserta la cotización si no existe otra del mismo tipo y fecha."""
        key = (rate.rate_type_id, rate.date)
        if key in self.__rates:
            raise ValueError("Ya existe una cotización para ese tipo y fecha.")
        self.__table.insert(self.__to_values(rate))
        self.__rates[key] = rate
        return rate

    def read_by_type_and_date(
        self, rate_type_id: int, date: datetime.date
    ) -> Optional[DollarRate]:
        """Devuelve la cotización del tipo y fecha indicados o None."""
        return self.__rates.get((rate_type_id, date))

    def read_history_by_type(self, rate_type_id: int) -> list[DollarRate]:
        """Devuelve las cotizaciones de un tipo ordenadas por fecha."""
        history = [
            rate
            for rate in self.__rates.values()
            if rate.rate_type_id == rate_type_id
        ]
        return sorted(history, key=lambda rate: rate.date)

    def read_all(self) -> list[DollarRate]:
        """Devuelve todas las cotizaciones ordenadas por fecha y tipo."""
        return sorted(
            self.__rates.values(),
            key=lambda rate: (rate.date, rate.rate_type_id),
        )

    def update(self, rate: DollarRate) -> DollarRate:
        """Actualiza en la base la cotización del mismo tipo y fecha."""
        key = (rate.rate_type_id, rate.date)
        if key not in self.__rates:
            raise ValueError("No existe una cotización para ese tipo y fecha.")
        self.__table.update(self.__to_values(rate))
        self.__rates[key] = rate
        return rate

    def delete(self, rate_type_id: int, date: datetime.date) -> bool:
        """Elimina de la base la cotización del tipo y fecha indicados."""
        key = (rate_type_id, date)
        if key not in self.__rates:
            return False
        self.__table.delete({"rate_type_id": rate_type_id, "date": date})
        del self.__rates[key]
        return True


# Alias en español usados por la validación de la consigna.
RepositorioGenero = GenreRepository
RepositorioEditorial = PublisherRepository
RepositorioMoneda = CurrencyRepository
RepositorioTipoCotizacion = ExchangeRateTypeRepository
RepositorioLibro = BookRepository
RepositorioPrecio = PriceRepository
RepositorioPrecioWeb = WebPriceRepository
RepositorioStock = StockRepository
RepositorioCotizacionDolar = DollarRateRepository
RepositorioAuditoria = AuditRepository
