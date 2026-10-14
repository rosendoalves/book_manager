"""Repositorios responsables de la persistencia de las entidades en CSV."""

import abc
import csv
import datetime
from pathlib import Path
from typing import Any, Generic, Optional, TypeVar

from book_manager.entities.entities import (
    BaseEntity,
    Book,
    Currency,
    DollarRate,
    ExchangeRateType,
    Genre,
    Price,
    Publisher,
    Stock,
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


class CsvFile:
    """Lee y escribe un archivo CSV con encabezados fijos."""

    def __init__(self, path: Path, fields: list[str]) -> None:
        """Guarda la ruta del archivo y los nombres de sus columnas.

        Args:
            path (Path): Ruta del archivo CSV.
            fields (list[str]): Encabezados de las columnas.
        """
        self.__path: Path = Path(path)
        self.__fields: list[str] = fields

    def read(self) -> list[dict[str, str]]:
        """Devuelve las filas del archivo, o una lista vacía si no existe."""
        if not self.__path.exists():
            return []
        with self.__path.open(encoding="utf-8", newline="") as file:
            return list(csv.DictReader(file))

    def write(self, rows: list[dict[str, Any]]) -> None:
        """Reescribe el archivo completo con las filas indicadas.

        Args:
            rows (list[dict[str, Any]]): Filas a guardar.
        """
        self.__path.parent.mkdir(parents=True, exist_ok=True)
        with self.__path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(
                file, fieldnames=self.__fields, lineterminator="\n"
            )
            writer.writeheader()
            writer.writerows(rows)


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


class CsvRepository(IRepository[T]):
    """Repositorio genérico que guarda las entidades en memoria y en CSV."""

    # Encabezados del CSV; cada subclase define los suyos.
    FIELDS: list[str] = []

    def __init__(self, path: Path) -> None:
        """Carga en memoria las entidades existentes en el archivo CSV.

        Args:
            path (Path): Ruta del archivo CSV.
        """
        self.__file: CsvFile = CsvFile(path, self.FIELDS)
        self.__entities: dict[int, T] = {}
        for row in self.__file.read():
            entity = self._from_row(row)
            self.__entities[entity.id] = entity

    @abc.abstractmethod
    def _from_row(self, row: dict[str, str]) -> T:
        """Construye una entidad a partir de una fila del CSV.

        Args:
            row (dict[str, str]): Fila leída del archivo.

        Returns:
            T: La entidad construida.
        """

    def __save(self) -> None:
        """Persiste todas las entidades en el archivo CSV."""
        self.__file.write([entity.to_dict() for entity in self.read_all()])

    def create(self, entity: T) -> T:
        """Agrega la entidad si su ID no existe y la persiste."""
        if entity.id in self.__entities:
            raise ValueError(f"Ya existe un registro con ID {entity.id}.")
        self.__entities[entity.id] = entity
        self.__save()
        return entity

    def read_by_id(self, id_: int) -> Optional[T]:
        """Devuelve la entidad con ese ID o None."""
        return self.__entities.get(id_)

    def read_all(self) -> list[T]:
        """Devuelve todas las entidades ordenadas por ID."""
        return [self.__entities[key] for key in sorted(self.__entities)]

    def update(self, entity: T) -> T:
        """Reemplaza la entidad con el mismo ID y persiste el cambio."""
        if entity.id not in self.__entities:
            raise ValueError(f"No existe un registro con ID {entity.id}.")
        self.__entities[entity.id] = entity
        self.__save()
        return entity

    def delete(self, id_: int) -> bool:
        """Elimina la entidad con ese ID y persiste el cambio."""
        if id_ not in self.__entities:
            return False
        del self.__entities[id_]
        self.__save()
        return True


class GenreRepository(CsvRepository[Genre]):
    """Persistencia de géneros."""

    FIELDS = ["id", "name", "description"]

    def _from_row(self, row: dict[str, str]) -> Genre:
        """Construye un Genre desde una fila del CSV."""
        return Genre(int(row["id"]), row["name"], row["description"])


class PublisherRepository(CsvRepository[Publisher]):
    """Persistencia de editoriales."""

    FIELDS = ["id", "name", "country", "contact"]

    def _from_row(self, row: dict[str, str]) -> Publisher:
        """Construye un Publisher desde una fila del CSV."""
        return Publisher(
            int(row["id"]), row["name"], row["country"], row["contact"]
        )


class CurrencyRepository(CsvRepository[Currency]):
    """Persistencia de monedas."""

    FIELDS = ["id", "code", "name", "symbol"]

    def _from_row(self, row: dict[str, str]) -> Currency:
        """Construye un Currency desde una fila del CSV."""
        return Currency(
            int(row["id"]), row["code"], row["name"], row["symbol"]
        )


class ExchangeRateTypeRepository(CsvRepository[ExchangeRateType]):
    """Persistencia de tipos de cotización."""

    FIELDS = ["id", "name", "description"]

    def _from_row(self, row: dict[str, str]) -> ExchangeRateType:
        """Construye un ExchangeRateType desde una fila del CSV."""
        return ExchangeRateType(
            int(row["id"]), row["name"], row["description"]
        )


class BookRepository(CsvRepository[Book]):
    """Persistencia de libros, resolviendo su editorial y su género."""

    FIELDS = [
        "id",
        "isbn",
        "title",
        "author",
        "publication_year",
        "publisher_id",
        "genre_id",
    ]

    def __init__(
        self,
        path: Path,
        publisher_repository: IRepository[Publisher],
        genre_repository: IRepository[Genre],
    ) -> None:
        """Recibe los repositorios necesarios para armar las relaciones.

        Args:
            path (Path): Ruta del archivo CSV.
            publisher_repository (IRepository[Publisher]): Editoriales.
            genre_repository (IRepository[Genre]): Géneros.
        """
        self.__publishers: IRepository[Publisher] = publisher_repository
        self.__genres: IRepository[Genre] = genre_repository
        super().__init__(path)

    def _from_row(self, row: dict[str, str]) -> Book:
        """Construye un Book desde una fila del CSV."""
        return Book(
            int(row["id"]),
            row["isbn"],
            row["title"],
            row["author"],
            int(row["publication_year"]),
            _get_related(
                self.__publishers, int(row["publisher_id"]), "editorial"
            ),
            _get_related(self.__genres, int(row["genre_id"]), "género"),
        )


class PriceRepository(CsvRepository[Price]):
    """Persistencia de precios, resolviendo su libro y su moneda."""

    FIELDS = ["id", "book_id", "currency_id", "amount"]

    def __init__(
        self,
        path: Path,
        book_repository: IRepository[Book],
        currency_repository: IRepository[Currency],
    ) -> None:
        """Recibe los repositorios necesarios para armar las relaciones.

        Args:
            path (Path): Ruta del archivo CSV.
            book_repository (IRepository[Book]): Libros.
            currency_repository (IRepository[Currency]): Monedas.
        """
        self.__books: IRepository[Book] = book_repository
        self.__currencies: IRepository[Currency] = currency_repository
        super().__init__(path)

    def _from_row(self, row: dict[str, str]) -> Price:
        """Construye un Price desde una fila del CSV."""
        return Price(
            int(row["id"]),
            _get_related(self.__books, int(row["book_id"]), "libro"),
            _get_related(
                self.__currencies, int(row["currency_id"]), "moneda"
            ),
            float(row["amount"]),
        )


class StockRepository(IStockRepository):
    """Persistencia del stock, identificado por el ID del libro."""

    FIELDS: list[str] = ["book_id", "quantity"]

    def __init__(self, path: Path, book_repository: IRepository[Book]) -> None:
        """Carga el stock existente resolviendo cada libro.

        Args:
            path (Path): Ruta del archivo CSV.
            book_repository (IRepository[Book]): Libros.
        """
        self.__file: CsvFile = CsvFile(path, self.FIELDS)
        self.__stocks: dict[int, Stock] = {}
        for row in self.__file.read():
            book = _get_related(book_repository, int(row["book_id"]), "libro")
            self.__stocks[book.id] = Stock(book, int(row["quantity"]))

    def __save(self) -> None:
        """Persiste todo el stock en el archivo CSV."""
        self.__file.write([stock.to_dict() for stock in self.read_all()])

    def create(self, stock: Stock) -> Stock:
        """Agrega el stock de un libro si todavía no tiene uno."""
        if stock.book_id in self.__stocks:
            raise ValueError(
                f"El libro con ID {stock.book_id} ya tiene stock."
            )
        self.__stocks[stock.book_id] = stock
        self.__save()
        return stock

    def read_by_book(self, book_id: int) -> Optional[Stock]:
        """Devuelve el stock del libro o None."""
        return self.__stocks.get(book_id)

    def read_all(self) -> list[Stock]:
        """Devuelve todo el stock ordenado por ID de libro."""
        return [self.__stocks[key] for key in sorted(self.__stocks)]

    def update(self, stock: Stock) -> Stock:
        """Reemplaza el stock existente del libro y persiste el cambio."""
        if stock.book_id not in self.__stocks:
            raise ValueError(
                f"No hay stock para el libro con ID {stock.book_id}."
            )
        self.__stocks[stock.book_id] = stock
        self.__save()
        return stock

    def delete(self, book_id: int) -> bool:
        """Elimina el stock del libro y persiste el cambio."""
        if book_id not in self.__stocks:
            return False
        del self.__stocks[book_id]
        self.__save()
        return True


class DollarRateRepository(IDollarRateRepository):
    """Persistencia del histórico de cotizaciones, por tipo y fecha."""

    FIELDS: list[str] = ["rate_type_id", "date", "buy", "sell"]

    def __init__(
        self, path: Path, type_repository: IRepository[ExchangeRateType]
    ) -> None:
        """Carga las cotizaciones existentes resolviendo cada tipo.

        Args:
            path (Path): Ruta del archivo CSV.
            type_repository (IRepository[ExchangeRateType]): Tipos.
        """
        self.__file: CsvFile = CsvFile(path, self.FIELDS)
        self.__rates: dict[tuple[int, datetime.date], DollarRate] = {}
        for row in self.__file.read():
            rate_type = _get_related(
                type_repository, int(row["rate_type_id"]), "tipo de cotización"
            )
            rate = DollarRate(
                rate_type,
                datetime.date.fromisoformat(row["date"]),
                float(row["buy"]),
                float(row["sell"]),
            )
            self.__rates[(rate.rate_type_id, rate.date)] = rate

    def __save(self) -> None:
        """Persiste todas las cotizaciones ordenadas por fecha y tipo."""
        self.__file.write([rate.to_dict() for rate in self.read_all()])

    def create(self, rate: DollarRate) -> DollarRate:
        """Agrega la cotización si no existe otra del mismo tipo y fecha."""
        key = (rate.rate_type_id, rate.date)
        if key in self.__rates:
            raise ValueError("Ya existe una cotización para ese tipo y fecha.")
        self.__rates[key] = rate
        self.__save()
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
        """Reemplaza la cotización existente del mismo tipo y fecha."""
        key = (rate.rate_type_id, rate.date)
        if key not in self.__rates:
            raise ValueError("No existe una cotización para ese tipo y fecha.")
        self.__rates[key] = rate
        self.__save()
        return rate

    def delete(self, rate_type_id: int, date: datetime.date) -> bool:
        """Elimina la cotización del tipo y fecha indicados."""
        key = (rate_type_id, date)
        if key not in self.__rates:
            return False
        del self.__rates[key]
        self.__save()
        return True
