"""Servicios de aplicación: reglas de negocio sobre los repositorios."""

import csv
import datetime
import functools
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Generic, Optional, TypeVar

import requests
from dotenv import load_dotenv
from openpyxl import Workbook
from openpyxl.styles import Font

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
from book_manager.repositories.repositories import (
    IDollarRateRepository,
    IRepository,
    IStockRepository,
)

T = TypeVar("T", bound=BaseEntity)
R = TypeVar("R", bound=BaseEntity)


def _check_registered(
    repository: IRepository[R], entity: R, name: str
) -> None:
    """Verifica que una entidad relacionada esté registrada.

    Args:
        repository (IRepository[R]): Repositorio donde buscarla.
        entity (R): Entidad relacionada.
        name (str): Nombre para el mensaje de error.

    Raises:
        ValueError: Si la entidad no está registrada.
    """
    if repository.read_by_id(entity.id) is None:
        raise ValueError(f"No existe {name} con ID {entity.id}.")


def _shorten(text: str, limit: int = 80) -> str:
    """Acorta un texto para que el detalle de auditoría sea breve.

    Args:
        text (str): Texto a acortar.
        limit (int): Cantidad máxima de caracteres.

    Returns:
        str: El texto, con puntos suspensivos si fue necesario recortarlo.
    """
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _describe_call(
    subject: str, function: Any, args: tuple, kwargs: dict, result: Any
) -> str:
    """Arma el detalle de auditoría de una operación exitosa.

    Muestra la entidad recibida, los demás argumentos en la forma
    nombre=valor y un resumen del resultado (cantidad, archivo, etc.).

    Args:
        subject (str): Nombre de lo que se opera (por ejemplo, "libro").
        function (Any): Método auditado, para conocer los nombres de sus
            parámetros.
        args (tuple): Argumentos posicionales, sin incluir self.
        kwargs (dict): Argumentos con nombre.
        result (Any): Valor devuelto por el método.

    Returns:
        str: Detalle breve de la operación.
    """
    names = function.__code__.co_varnames[1: function.__code__.co_argcount]
    values = dict(zip(names, args))
    values.update(kwargs)
    parts = []
    entity_shown = False
    for name, value in values.items():
        if value is None:
            continue
        if isinstance(value, (BaseEntity, Stock)):
            # En una edición el segundo objeto solo trae los datos nuevos.
            if not entity_shown:
                parts.append(_shorten(f"{subject} {value}"))
                entity_shown = True
        elif isinstance(value, list):
            parts.append(f"{name}={len(value)} elementos")
        else:
            parts.append(f"{name}={_shorten(str(value), 60)}")
    if isinstance(result, bool):
        if not result:
            parts.append("no se encontró el registro")
    elif isinstance(result, int):
        parts.append(f"resultado={result}")
    elif isinstance(result, Path):
        parts.append(f"archivo={result}")
    elif isinstance(result, list):
        parts.append(f"registros={len(result)}")
    return ", ".join(parts)


def _safe_record(service: Any, action: str, detail: str) -> None:
    """Registra una auditoría sin que su falla afecte a la operación.

    Si guardar la auditoría falla, solo se muestra un aviso: la operación
    ya se realizó (o ya falló por su propio motivo) y ese resultado no
    debe cambiar ni quedar tapado por el error de la auditoría.

    Args:
        service (Any): Servicio auditado.
        action (str): Acción a registrar.
        detail (str): Detalle de lo realizado.
    """
    try:
        service.record_audit(action, detail)
    except Exception as error:
        print(f"Aviso: no se pudo registrar la auditoría: {error}")


def audited(action: str, subject: str = "") -> Any:
    """Crea un decorador que audita los métodos de un servicio.

    Si el método termina bien, registra la acción con el detalle de lo
    realizado; si falla, registra el error y lo vuelve a lanzar. Si el
    guardado de la auditoría falla solo se muestra un aviso. Cuando un
    método auditado llama a otro del mismo servicio, solo se registra la
    operación externa.

    Args:
        action (str): Verbo de la acción (por ejemplo, "Crear").
        subject (str): Sobre qué actúa. Si se omite, se usa ENTITY_NAME
            del servicio.

    Returns:
        Any: El decorador a aplicar sobre el método.
    """

    def decorator(function: Any) -> Any:
        """Envuelve el método para registrar su auditoría.

        Args:
            function (Any): Método del servicio a auditar.

        Returns:
            Any: El método envuelto.
        """

        @functools.wraps(function)
        def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
            """Ejecuta el método y registra la operación.

            Args:
                self (Any): Servicio que ejecuta la operación.
                *args (Any): Argumentos posicionales del método.
                **kwargs (Any): Argumentos con nombre del método.

            Returns:
                Any: Lo que devuelve el método original.

            Raises:
                Exception: La del método original, luego de auditarla.
            """
            name = f"{action} {subject or self.ENTITY_NAME}"
            outermost = self.begin_audit()
            try:
                result = function(self, *args, **kwargs)
            except Exception as error:
                if outermost:
                    details = _describe_call(
                        subject or self.ENTITY_NAME,
                        function,
                        args,
                        kwargs,
                        None,
                    )
                    _safe_record(
                        self,
                        name,
                        _shorten(f"Error: {error} ({details})", 300),
                    )
                raise
            finally:
                self.end_audit()
            if outermost:
                _safe_record(
                    self,
                    name,
                    _describe_call(
                        subject or self.ENTITY_NAME,
                        function,
                        args,
                        kwargs,
                        result,
                    ),
                )
            return result

        return wrapper

    return decorator


class AuditedService:
    """Base de los servicios cuyas operaciones se registran en auditoría."""

    # Nombre de lo que opera el servicio, usado en la acción auditada.
    ENTITY_NAME: str = "registro"

    def __init__(self) -> None:
        """Inicializa el servicio sin auditor ni operaciones en curso."""
        self.__auditor: Optional["AuditService"] = None
        self.__depth: int = 0

    def set_auditor(self, auditor: "AuditService") -> None:
        """Define el servicio donde se registran las auditorías.

        Args:
            auditor (AuditService): Servicio de auditoría.
        """
        self.__auditor = auditor

    def record_audit(self, action: str, details: str) -> None:
        """Registra una operación; no hace nada si no hay auditor.

        Args:
            action (str): Acción realizada.
            details (str): Detalle de la operación.
        """
        if self.__auditor is not None:
            self.__auditor.record(action, details)

    def reload_auditor(self) -> None:
        """Vuelve a leer las auditorías guardadas, si hay auditor.

        Se usa cuando otro proceso también escribió auditorías, para que
        los próximos registros no repitan identificadores.
        """
        if self.__auditor is not None:
            self.__auditor.reload()

    def begin_audit(self) -> bool:
        """Marca el inicio de una operación auditada.

        Returns:
            bool: True si es la operación más externa, la única que se
                registra.
        """
        self.__depth += 1
        return self.__depth == 1

    def end_audit(self) -> None:
        """Marca el fin de una operación auditada."""
        self.__depth -= 1


class CrudService(AuditedService, Generic[T]):
    """Coordina las operaciones CRUD de una entidad con su repositorio."""

    def __init__(self, repository: IRepository[T]) -> None:
        """Inicializa el servicio con el repositorio de la entidad.

        Args:
            repository (IRepository[T]): Repositorio de la entidad.
        """
        super().__init__()
        self.__repository: IRepository[T] = repository

    def reload(self) -> None:
        """Vuelve a leer los datos guardados de la entidad."""
        self.__repository.reload()

    def next_id(self) -> int:
        """Devuelve el próximo ID libre para una nueva entidad."""
        last_id = 0
        for entity in self.read_all():
            if entity.id > last_id:
                last_id = entity.id
        return last_id + 1

    def validate(self, entity: T) -> None:
        """Aplica las reglas de negocio antes de guardar una entidad.

        Por defecto no hay reglas; las subclases lo redefinen.

        Args:
            entity (T): Entidad a validar.

        Raises:
            ValueError: Si la entidad no cumple una regla de negocio.
        """

    @audited("Crear")
    def create(self, entity: T) -> T:
        """Valida y registra una entidad nueva."""
        self.validate(entity)
        return self.__repository.create(entity)

    def read_by_id(self, entity_id: int) -> Optional[T]:
        """Busca una entidad por su identificador."""
        return self.__repository.read_by_id(entity_id)

    def read_all(self) -> list[T]:
        """Devuelve todas las entidades registradas."""
        return self.__repository.read_all()

    @audited("Actualizar")
    def update(self, entity: T) -> T:
        """Valida y guarda los cambios de una entidad existente."""
        self.validate(entity)
        return self.__repository.update(entity)

    @audited("Actualizar")
    def edit(self, entity: T, changes: T) -> T:
        """Aplica los cambios sobre la entidad existente y los guarda.

        Se modifica el mismo objeto (en lugar de reemplazarlo) para que las
        entidades que lo referencian vean los datos nuevos.

        Args:
            entity (T): Entidad registrada que se quiere modificar.
            changes (T): Entidad ya validada con los datos nuevos.

        Returns:
            T: La entidad modificada.
        """
        if changes.id != entity.id:
            raise ValueError("Los cambios corresponden a otro registro.")
        self.validate(changes)
        entity.update_from(changes)
        return self.update(entity)

    @audited("Eliminar")
    def delete(self, entity_id: int) -> bool:
        """Elimina una entidad si ningún otro registro la usa."""
        self.check_can_delete(entity_id)
        return self.__repository.delete(entity_id)

    def check_can_delete(self, entity_id: int) -> None:
        """Verifica que ningún otro registro use la entidad.

        Por defecto no hay dependencias; las subclases lo redefinen.

        Args:
            entity_id (int): ID de la entidad a eliminar.

        Raises:
            ValueError: Si la entidad está en uso.
        """


class AuditService(CrudService[Audit]):
    """Registra y consulta las auditorías. No se audita a sí mismo."""

    ENTITY_NAME: str = "auditoría"

    def record(self, action: str, details: str) -> Audit:
        """Registra una operación con la fecha y hora actuales.

        Args:
            action (str): Acción realizada.
            details (str): Detalle de la operación.

        Returns:
            Audit: El registro de auditoría creado.
        """
        return self.create(
            Audit(self.next_id(), action, datetime.datetime.now(), details)
        )

    def record_audit(self, action: str, details: str) -> None:
        """No registra nada: auditar la auditoría sería recursivo.

        Args:
            action (str): Acción realizada.
            details (str): Detalle de la operación.
        """


class GenreService(CrudService[Genre]):
    """Operaciones para géneros literarios."""

    ENTITY_NAME: str = "género"

    def __init__(
        self,
        repository: IRepository[Genre],
        book_repository: IRepository[Book],
    ) -> None:
        """Recibe los repositorios de géneros y de libros.

        Args:
            repository (IRepository[Genre]): Géneros.
            book_repository (IRepository[Book]): Libros, para las relaciones.
        """
        super().__init__(repository)
        self.__books: IRepository[Book] = book_repository

    def check_can_delete(self, entity_id: int) -> None:
        """Impide eliminar un género que tenga libros."""
        for book in self.__books.read_all():
            if book.genre.id == entity_id:
                raise ValueError(
                    "El género tiene libros y no se puede eliminar."
                )


class PublisherService(CrudService[Publisher]):
    """Operaciones para editoriales."""

    ENTITY_NAME: str = "editorial"

    def __init__(
        self,
        repository: IRepository[Publisher],
        book_repository: IRepository[Book],
    ) -> None:
        """Recibe los repositorios de editoriales y de libros.

        Args:
            repository (IRepository[Publisher]): Editoriales.
            book_repository (IRepository[Book]): Libros, para las relaciones.
        """
        super().__init__(repository)
        self.__books: IRepository[Book] = book_repository

    def check_can_delete(self, entity_id: int) -> None:
        """Impide eliminar una editorial que tenga libros."""
        for book in self.__books.read_all():
            if book.publisher.id == entity_id:
                raise ValueError(
                    "La editorial tiene libros y no se puede eliminar."
                )


class CurrencyService(CrudService[Currency]):
    """Operaciones para monedas."""

    ENTITY_NAME: str = "moneda"

    def __init__(
        self,
        repository: IRepository[Currency],
        price_repository: IRepository[Price],
    ) -> None:
        """Recibe los repositorios de monedas y de precios.

        Args:
            repository (IRepository[Currency]): Monedas.
            price_repository (IRepository[Price]): Precios.
        """
        super().__init__(repository)
        self.__prices: IRepository[Price] = price_repository

    def validate(self, entity: Currency) -> None:
        """Impide que dos monedas compartan código."""
        for existing in self.read_all():
            if existing.code == entity.code and existing.id != entity.id:
                raise ValueError(
                    f"Ya existe una moneda con código {entity.code}."
                )

    def check_can_delete(self, entity_id: int) -> None:
        """Impide eliminar una moneda usada en precios."""
        for price in self.__prices.read_all():
            if price.currency.id == entity_id:
                raise ValueError(
                    "La moneda tiene precios y no se puede eliminar."
                )


class ExchangeRateTypeService(CrudService[ExchangeRateType]):
    """Operaciones para tipos de cotización."""

    ENTITY_NAME: str = "tipo de cotización"

    def __init__(
        self,
        repository: IRepository[ExchangeRateType],
        rate_repository: IDollarRateRepository,
    ) -> None:
        """Recibe los repositorios de tipos y de cotizaciones.

        Args:
            repository (IRepository[ExchangeRateType]): Tipos de cotización.
            rate_repository (IDollarRateRepository): Cotizaciones.
        """
        super().__init__(repository)
        self.__rates: IDollarRateRepository = rate_repository

    def check_can_delete(self, entity_id: int) -> None:
        """Impide eliminar un tipo que tenga cotizaciones."""
        if self.__rates.read_history_by_type(entity_id):
            raise ValueError(
                "El tipo tiene cotizaciones y no se puede eliminar."
            )


class BookService(CrudService[Book]):
    """Operaciones para libros, con ISBN único."""

    ENTITY_NAME: str = "libro"

    def __init__(
        self,
        repository: IRepository[Book],
        publisher_repository: IRepository[Publisher],
        genre_repository: IRepository[Genre],
        price_repository: IRepository[Price],
        stock_repository: IStockRepository,
        web_price_repository: IRepository[WebPrice],
    ) -> None:
        """Recibe los repositorios de libros y de sus relaciones.

        Args:
            repository (IRepository[Book]): Libros.
            publisher_repository (IRepository[Publisher]): Editoriales.
            genre_repository (IRepository[Genre]): Géneros.
            price_repository (IRepository[Price]): Precios.
            stock_repository (IStockRepository): Stock.
            web_price_repository (IRepository[WebPrice]): Precios web.
        """
        super().__init__(repository)
        self.__publishers: IRepository[Publisher] = publisher_repository
        self.__genres: IRepository[Genre] = genre_repository
        self.__prices: IRepository[Price] = price_repository
        self.__stocks: IStockRepository = stock_repository
        self.__web_prices: IRepository[WebPrice] = web_price_repository

    def validate(self, entity: Book) -> None:
        """Valida la editorial y el género, y que el ISBN no se repita."""
        _check_registered(self.__publishers, entity.publisher, "editorial")
        _check_registered(self.__genres, entity.genre, "género")
        for existing in self.read_all():
            if existing.isbn == entity.isbn and existing.id != entity.id:
                raise ValueError(
                    f"Ya existe un libro con ISBN {entity.isbn}."
                )

    def check_can_delete(self, entity_id: int) -> None:
        """Impide eliminar un libro con precios, precios web o stock."""
        for price in self.__prices.read_all():
            if price.book.id == entity_id:
                raise ValueError(
                    "El libro tiene precios y no se puede eliminar."
                )
        for web_price in self.__web_prices.read_all():
            if web_price.book.id == entity_id:
                raise ValueError(
                    "El libro tiene precios web y no se puede eliminar."
                )
        if self.__stocks.read_by_book(entity_id) is not None:
            raise ValueError("El libro tiene stock y no se puede eliminar.")


class PriceService(CrudService[Price]):
    """Operaciones para precios, incluida la cotización en pesos."""

    ENTITY_NAME: str = "precio"

    # Monedas entre las que se puede convertir con la cotización del dólar.
    DOLLAR_CODE: str = "USD"
    PESO_CODE: str = "ARS"

    def __init__(
        self,
        repository: IRepository[Price],
        book_repository: IRepository[Book],
        currency_repository: IRepository[Currency],
    ) -> None:
        """Recibe los repositorios de precios, libros y monedas.

        Args:
            repository (IRepository[Price]): Precios.
            book_repository (IRepository[Book]): Libros.
            currency_repository (IRepository[Currency]): Monedas.
        """
        super().__init__(repository)
        self.__books: IRepository[Book] = book_repository
        self.__currencies: IRepository[Currency] = currency_repository

    def validate(self, entity: Price) -> None:
        """Valida el libro y la moneda, y que no se repita el precio.

        Un libro no puede tener dos precios en la misma moneda.
        """
        _check_registered(self.__books, entity.book, "libro")
        _check_registered(self.__currencies, entity.currency, "moneda")
        for existing in self.read_all():
            same_book = existing.book.id == entity.book.id
            same_currency = existing.currency.id == entity.currency.id
            if same_book and same_currency and existing.id != entity.id:
                raise ValueError(
                    "El libro ya tiene un precio en "
                    f"{entity.currency.code}."
                )

    def find_price(self, book_id: int, currency_code: str) -> Optional[Price]:
        """Busca el precio de un libro en una moneda.

        Args:
            book_id (int): ID del libro.
            currency_code (str): Código ISO de la moneda.

        Returns:
            Optional[Price]: El precio o None si no está cargado.
        """
        for price in self.read_all():
            same_book = price.book.id == book_id
            if same_book and price.currency.code == currency_code.upper():
                return price
        return None

    def quote_in_pesos(self, book_id: int, rate: DollarRate) -> float:
        """Cotiza en pesos el precio en dólares de un libro.

        Args:
            book_id (int): ID del libro.
            rate (DollarRate): Cotización a usar (se toma el valor de venta).

        Returns:
            float: Precio en pesos, redondeado a dos decimales.

        Raises:
            ValueError: Si el libro no tiene precio en dólares.
        """
        price = self.find_price(book_id, self.DOLLAR_CODE)
        if price is None:
            raise ValueError("El libro no tiene precio en USD.")
        return round(price.amount * rate.sell, 2)

    def price_in(
        self, book_id: int, currency_code: str, rate: Optional[DollarRate]
    ) -> Optional[float]:
        """Devuelve el precio de un libro en una moneda.

        Si no está cargado, lo convierte entre pesos y dólares con el
        valor de venta de la cotización.

        Args:
            book_id (int): ID del libro.
            currency_code (str): Código ISO de la moneda.
            rate (Optional[DollarRate]): Cotización para convertir.

        Returns:
            Optional[float]: El precio, o None si no se puede obtener.
        """
        code = currency_code.upper()
        price = self.find_price(book_id, code)
        if price is not None:
            return price.amount
        if rate is None:
            return None
        if code == self.PESO_CODE:
            dollars = self.find_price(book_id, self.DOLLAR_CODE)
            if dollars is not None:
                return round(dollars.amount * rate.sell, 2)
        if code == self.DOLLAR_CODE:
            pesos = self.find_price(book_id, self.PESO_CODE)
            if pesos is not None:
                return round(pesos.amount / rate.sell, 2)
        return None

    def bimonetary_list(
        self, currency_code: str, rate: Optional[DollarRate]
    ) -> list[tuple[Book, Optional[float], Optional[float]]]:
        """Lista cada libro con su precio en pesos y en otra moneda.

        Args:
            currency_code (str): Código ISO de la otra moneda.
            rate (Optional[DollarRate]): Cotización para convertir.

        Returns:
            list[tuple[Book, Optional[float], Optional[float]]]: Libro,
                precio en pesos y precio en la otra moneda.

        Raises:
            ValueError: Si la moneda elegida es el peso.
        """
        if currency_code.upper() == self.PESO_CODE:
            raise ValueError("Elegí una moneda distinta del peso.")
        return [
            (
                book,
                self.price_in(book.id, self.PESO_CODE, rate),
                self.price_in(book.id, currency_code, rate),
            )
            for book in self.__books.read_all()
        ]

    @audited("Exportar", "precios")
    def export_csv(self, path: Path, rate: Optional[DollarRate]) -> int:
        """Exporta a CSV los precios de los libros, una columna por moneda.

        Args:
            path (Path): Ruta del CSV a generar.
            rate (Optional[DollarRate]): Cotización para convertir.

        Returns:
            int: Cantidad de libros exportados.
        """
        codes = [currency.code for currency in self.__currencies.read_all()]
        books = self.__books.read_all()
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(["book_id", "isbn", "title"] + codes)
            for book in books:
                prices = [self.price_in(book.id, code, rate) for code in codes]
                writer.writerow(
                    [book.id, book.isbn, book.title]
                    + ["" if price is None else price for price in prices]
                )
        return len(books)


class WebPriceService(CrudService[WebPrice]):
    """Operaciones para los datos extraídos de la web de Cúspide."""

    ENTITY_NAME: str = "precio web"

    # Carpeta donde se guardan los reportes en Excel.
    REPORTS_DIR: Path = Path(__file__).resolve().parent.parent / "reportes"

    # Carpeta desde la que se importa book_manager al lanzar el scraper.
    SOURCE_DIR: Path = Path(__file__).resolve().parent.parent.parent

    # Prefijo de la línea con la que el scraper informa su archivo de alertas.
    ALERTS_MARKER: str = "ARCHIVO_ALERTAS="

    def __init__(
        self,
        repository: IRepository[WebPrice],
        book_repository: IRepository[Book],
        price_repository: IRepository[Price],
        database_url: str = "",
        rate_service: Optional["DollarRateService"] = None,
    ) -> None:
        """Recibe los repositorios de precios web, libros y precios.

        Args:
            repository (IRepository[WebPrice]): Precios web.
            book_repository (IRepository[Book]): Libros, para validar.
            price_repository (IRepository[Price]): Precios internos, para
                compararlos con los de la web.
            database_url (str): URL de la base que debe usar el scraper al
                ejecutarse en otro proceso. Si está vacía, usa la de su
                configuración por defecto.
            rate_service (Optional[DollarRateService]): Cotizaciones del
                dólar, para convertir los precios internos en dólares. Si
                no se indica, esos libros no se comparan.
        """
        super().__init__(repository)
        self.__books: IRepository[Book] = book_repository
        self.__prices: IRepository[Price] = price_repository
        self.__database_url: str = database_url
        self.__rates: Optional["DollarRateService"] = rate_service

    def validate(self, entity: WebPrice) -> None:
        """Valida que el libro del precio web esté registrado."""
        _check_registered(self.__books, entity.book, "libro")

    @staticmethod
    def validate_threshold(threshold: float) -> None:
        """Valida el porcentaje de diferencia que dispara una alerta.

        Args:
            threshold (float): Porcentaje de diferencia ingresado.

        Raises:
            ValueError: Si no es un número mayor o igual a cero.
        """
        is_number = isinstance(threshold, (int, float))
        if not is_number or isinstance(threshold, bool) or threshold < 0:
            raise ValueError(
                "La diferencia debe ser un número mayor o igual a 0."
            )

    def __internal_price(
        self, book_id: int, rate: Optional[DollarRate]
    ) -> Optional[float]:
        """Busca el precio interno de un libro, expresado en pesos.

        Si el libro tiene precio en pesos se usa ese; si solo lo tiene en
        dólares, se convierte con el valor de venta de la cotización.

        Args:
            book_id (int): ID del libro.
            rate (Optional[DollarRate]): Cotización oficial para convertir
                los precios en dólares.

        Returns:
            Optional[float]: El precio en pesos, o None si no está cargado
                o no hay cotización para convertirlo.
        """
        dollars: Optional[float] = None
        for price in self.__prices.read_all():
            if price.book.id != book_id:
                continue
            if price.currency.code == PriceService.PESO_CODE:
                return price.amount
            if price.currency.code == PriceService.DOLLAR_CODE:
                dollars = price.amount
        if dollars is None or rate is None:
            return None
        return round(dollars * rate.sell, 2)

    def price_alerts(
        self, web_prices: list[WebPrice], threshold: float
    ) -> list[tuple[WebPrice, float, float]]:
        """Compara los precios web con los internos, expresados en pesos.

        Una alerta se genera cuando el precio web difiere del interno en
        más del porcentaje indicado, ya sea más caro o más barato. Los
        libros con precio interno solo en dólares se convierten con la
        última cotización oficial (valor de venta, como en la cotización
        de precios). Se omiten los libros sin precio interno, con precio
        0, o en dólares cuando no hay cotización oficial disponible.

        Args:
            web_prices (list[WebPrice]): Precios web a comparar.
            threshold (float): Porcentaje de diferencia que dispara la
                alerta.

        Returns:
            list[tuple[WebPrice, float, float]]: Precio web, precio
                interno en pesos y diferencia porcentual (con dos
                decimales).

        Raises:
            ValueError: Si el porcentaje no es válido.
        """
        self.validate_threshold(threshold)
        rate = self.__rates.latest_official() if self.__rates else None
        alerts: list[tuple[WebPrice, float, float]] = []
        for web_price in web_prices:
            internal = self.__internal_price(web_price.book.id, rate)
            if not internal:
                continue
            percent = abs(web_price.price - internal) / internal * 100
            if percent > threshold:
                alerts.append((web_price, internal, round(percent, 2)))
        return alerts

    @audited("Generar", "alertas")
    def export_alerts(
        self, path: Path, web_prices: list[WebPrice], threshold: float
    ) -> int:
        """Genera el CSV de alertas de diferencia de precios.

        El archivo se escribe siempre; si no hay alertas solo lleva el
        encabezado. La diferencia es precio web menos precio interno, y el
        precio interno va siempre en pesos (convertido si estaba en
        dólares).

        Args:
            path (Path): Ruta del CSV a generar.
            web_prices (list[WebPrice]): Precios web a comparar.
            threshold (float): Porcentaje de diferencia que dispara la
                alerta.

        Returns:
            int: Cantidad de alertas generadas.

        Raises:
            ValueError: Si el porcentaje no es válido.
        """
        alerts = self.price_alerts(web_prices, threshold)
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(
                [
                    "book_id",
                    "isbn",
                    "title",
                    "internal_price",
                    "web_price",
                    "difference",
                    "difference_percent",
                    "url",
                    "extracted_at",
                ]
            )
            for web_price, internal, percent in alerts:
                writer.writerow(
                    [
                        web_price.book.id,
                        web_price.book.isbn,
                        web_price.book.title,
                        internal,
                        web_price.price,
                        round(web_price.price - internal, 2),
                        percent,
                        web_price.url,
                        web_price.extracted_at.isoformat(
                            timespec="seconds"
                        ),
                    ]
                )
        return len(alerts)

    @audited("Ejecutar", "scraping")
    def run_scraper(self, threshold: float) -> Path:
        """Ejecuta el scraper en un proceso aparte y relee los datos.

        El reactor de Twisted solo puede iniciarse una vez por proceso;
        por eso cada ejecución lanza un intérprete nuevo. Al terminar se
        recargan los precios web y las auditorías que escribió ese proceso.

        Args:
            threshold (float): Porcentaje de diferencia que dispara una
                alerta.

        Returns:
            Path: Ruta del archivo de alertas generado.

        Raises:
            ValueError: Si el porcentaje no es válido o el scraper falla.
        """
        self.validate_threshold(threshold)
        environment = dict(os.environ)
        environment["PYTHONIOENCODING"] = "utf-8"
        environment["PYTHONPATH"] = os.pathsep.join(
            filter(None, [str(self.SOURCE_DIR), environment.get("PYTHONPATH")])
        )
        if self.__database_url:
            environment["DATABASE_URL"] = self.__database_url
        try:
            result = subprocess.run(
                [sys.executable, "-m", "book_manager.scraper", str(threshold)],
                cwd=self.SOURCE_DIR,
                env=environment,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
        finally:
            self.reload()
            self.reload_auditor()
        if result.returncode != 0:
            lines = (result.stderr or result.stdout).strip().splitlines()
            reason = lines[-1] if lines else f"código {result.returncode}"
            raise ValueError(f"El scraping falló: {reason}")
        for line in reversed(result.stdout.splitlines()):
            if line.startswith(self.ALERTS_MARKER):
                return Path(line[len(self.ALERTS_MARKER):].strip())
        raise ValueError("El scraping no informó el archivo de alertas.")

    @audited("Generar", "reporte")
    def export_report(self, folder: Optional[Path] = None) -> Path:
        """Genera el reporte en Excel de precios internos y precios web.

        Incluye todos los precios web registrados, del más reciente al más
        antiguo. Si un libro no tiene precio interno en pesos, el precio
        interno y la diferencia quedan vacíos.

        Args:
            folder (Optional[Path]): Carpeta del reporte. Por defecto, la
                carpeta reportes.

        Returns:
            Path: Ruta del archivo generado.
        """
        folder = Path(folder) if folder else self.REPORTS_DIR
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        path = folder / f"web_price_report_{stamp}.xlsx"

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Precios web"
        sheet.append(
            [
                "Libro",
                "Precio interno",
                "Precio web",
                "Diferencia",
                "Fecha de extracción",
            ]
        )
        for cell in sheet[1]:
            cell.font = Font(bold=True)
        web_prices = sorted(
            self.read_all(), key=lambda web_price: web_price.extracted_at,
            reverse=True,
        )
        for web_price in web_prices:
            internal = self.__internal_price(web_price.book.id)
            difference = (
                None if internal is None
                else round(web_price.price - internal, 2)
            )
            sheet.append(
                [
                    web_price.book.title,
                    internal,
                    web_price.price,
                    difference,
                    web_price.extracted_at.replace(microsecond=0),
                ]
            )
        # Formato de moneda para los importes y de fecha para la extracción.
        for row in sheet.iter_rows(min_row=2):
            for cell in row[1:4]:
                cell.number_format = "#,##0.00"
            row[4].number_format = "dd/mm/yyyy hh:mm"
        for column, width in zip("ABCDE", (45, 16, 16, 16, 20)):
            sheet.column_dimensions[column].width = width

        path.parent.mkdir(parents=True, exist_ok=True)
        workbook.save(path)
        return path


class StockService(AuditedService):
    """Coordina consultas, persistencia y movimientos de stock."""

    ENTITY_NAME: str = "stock"

    def __init__(
        self,
        repository: IStockRepository,
        book_repository: IRepository[Book],
    ) -> None:
        """Inicializa el servicio con los repositorios de stock y libros.

        Args:
            repository (IStockRepository): Repositorio de stock.
            book_repository (IRepository[Book]): Libros, para validar.
        """
        super().__init__()
        self.__repository: IStockRepository = repository
        self.__books: IRepository[Book] = book_repository

    @audited("Crear")
    def create(self, stock: Stock) -> Stock:
        """Valida que el libro exista y registra su stock inicial."""
        _check_registered(self.__books, stock.book, "libro")
        return self.__repository.create(stock)

    def read_by_book(self, book_id: int) -> Optional[Stock]:
        """Busca el stock asociado a un libro."""
        return self.__repository.read_by_book(book_id)

    def read_all(self) -> list[Stock]:
        """Devuelve todo el stock registrado."""
        return self.__repository.read_all()

    @audited("Corregir")
    def set_quantity(self, book_id: int, quantity: int) -> Stock:
        """Corrige la cantidad disponible de un libro.

        Args:
            book_id (int): ID del libro.
            quantity (int): Nueva cantidad.

        Returns:
            Stock: El stock actualizado.
        """
        stock = self.__get_stock(book_id)
        stock.quantity = quantity
        return self.__repository.update(stock)

    @audited("Eliminar")
    def delete(self, book_id: int) -> bool:
        """Elimina el registro de stock de un libro."""
        return self.__repository.delete(book_id)

    @audited("Agregar")
    def add_units(self, book_id: int, units: int) -> Stock:
        """Ingresa unidades y persiste el nuevo valor.

        Args:
            book_id (int): ID del libro.
            units (int): Unidades a ingresar.

        Returns:
            Stock: El stock actualizado.
        """
        stock = self.__get_stock(book_id)
        stock.add_units(units)
        return self.__repository.update(stock)

    @audited("Retirar")
    def remove_units(self, book_id: int, units: int) -> Stock:
        """Retira unidades disponibles y persiste el nuevo valor.

        Args:
            book_id (int): ID del libro.
            units (int): Unidades a retirar.

        Returns:
            Stock: El stock actualizado.
        """
        stock = self.__get_stock(book_id)
        stock.remove_units(units)
        return self.__repository.update(stock)

    def __get_stock(self, book_id: int) -> Stock:
        """Obtiene el stock o informa que el libro no tiene registro."""
        stock = self.__repository.read_by_book(book_id)
        if stock is None:
            raise ValueError(f"No hay stock para el libro con ID {book_id}.")
        return stock


class DollarRateService(AuditedService):
    """Coordina el CRUD y las consultas del histórico de cotizaciones."""

    ENTITY_NAME: str = "cotización"

    # Hora argentina, para fechar las cotizaciones de la API.
    ARGENTINA_TZ: datetime.timezone = datetime.timezone(
        datetime.timedelta(hours=-3)
    )

    def __init__(
        self,
        repository: IDollarRateRepository,
        type_repository: IRepository[ExchangeRateType],
    ) -> None:
        """Inicializa el servicio con los repositorios de cotizaciones.

        Args:
            repository (IDollarRateRepository): Repositorio de cotizaciones.
            type_repository (IRepository[ExchangeRateType]): Tipos de
                cotización, para validar.
        """
        super().__init__()
        self.__repository: IDollarRateRepository = repository
        self.__types: IRepository[ExchangeRateType] = type_repository

    @audited("Crear")
    def create(self, rate: DollarRate) -> DollarRate:
        """Valida que el tipo exista y registra una cotización nueva."""
        _check_registered(self.__types, rate.rate_type, "tipo de cotización")
        return self.__repository.create(rate)

    def read_by_type_and_date(
        self, rate_type_id: int, date: datetime.date
    ) -> Optional[DollarRate]:
        """Busca la cotización de un tipo en una fecha específica."""
        return self.__repository.read_by_type_and_date(rate_type_id, date)

    def read_history_by_type(self, rate_type_id: int) -> list[DollarRate]:
        """Devuelve el histórico cronológico de un tipo de cotización."""
        return self.__repository.read_history_by_type(rate_type_id)

    def read_all(self) -> list[DollarRate]:
        """Devuelve todas las cotizaciones registradas."""
        return self.__repository.read_all()

    def read_latest_by_type(self, rate_type_id: int) -> Optional[DollarRate]:
        """Devuelve la cotización más reciente de un tipo, si existe."""
        history = self.read_history_by_type(rate_type_id)
        return history[-1] if history else None

    def latest_official(self) -> Optional[DollarRate]:
        """Devuelve la cotización oficial más reciente.

        Se consideran los tipos cuyo nombre empieza con "Oficial" y se
        elige la cotización de fecha más reciente entre ellos.

        Returns:
            Optional[DollarRate]: La cotización, o None si no hay
                ninguna de un tipo oficial.
        """
        latest = [
            self.read_latest_by_type(rate_type.id)
            for rate_type in self.__types.read_all()
            if rate_type.name.startswith("Oficial")
        ]
        found = [rate for rate in latest if rate is not None]
        return max(found, key=lambda rate: rate.date) if found else None

    @audited("Actualizar")
    def update_values(
        self,
        rate_type_id: int,
        date: datetime.date,
        buy: float,
        sell: float,
    ) -> DollarRate:
        """Valida y persiste los valores de una cotización existente.

        Args:
            rate_type_id (int): ID del tipo de cotización.
            date (datetime.date): Fecha de la cotización.
            buy (float): Nuevo valor de compra.
            sell (float): Nuevo valor de venta.

        Returns:
            DollarRate: La cotización actualizada.
        """
        rate = self.read_by_type_and_date(rate_type_id, date)
        if rate is None:
            raise ValueError("No existe una cotización para ese tipo y fecha.")
        rate.update_values(buy, sell)
        return self.__repository.update(rate)

    @audited("Eliminar")
    def delete(self, rate_type_id: int, date: datetime.date) -> bool:
        """Elimina una cotización por su clave compuesta."""
        return self.__repository.delete(rate_type_id, date)

    @audited("Descargar", "cotizaciones")
    def fetch_rates(self) -> list[DollarRate]:
        """Descarga las cotizaciones de la API (API_URL en .env) y las guarda.

        Cada cotización va al tipo cuya descripción tiene la URL de su
        casa, que se crea si no existe. Si ya hay una cotización de ese
        tipo y fecha, se actualiza.

        Returns:
            list[DollarRate]: Las cotizaciones registradas o actualizadas.

        Raises:
            ValueError: Si falta API_URL o no se pudo consultar la API.
        """
        load_dotenv()
        api_url = os.getenv("API_URL", "").rstrip("/")
        if not api_url:
            raise ValueError("Falta la variable API_URL en el archivo .env.")
        saved = []
        for item in self.__download(api_url):
            buy, sell = item.get("compra"), item.get("venta")
            if buy is None or sell is None or sell < buy:
                continue
            rate_type = self.__find_or_create_type(
                f"{api_url}/{item['casa']}", f"{item['nombre']} (DolarAPI)"
            )
            date = (
                datetime.datetime.fromisoformat(item["fechaActualizacion"])
                .astimezone(self.ARGENTINA_TZ)
                .date()
            )
            if self.read_by_type_and_date(rate_type.id, date) is None:
                saved.append(
                    self.create(DollarRate(rate_type, date, buy, sell))
                )
            else:
                saved.append(
                    self.update_values(rate_type.id, date, buy, sell)
                )
        return saved

    @staticmethod
    def __download(api_url: str) -> list[dict[str, Any]]:
        """Descarga las cotizaciones de la API.

        Args:
            api_url (str): URL de la API.

        Returns:
            list[dict[str, Any]]: Cotizaciones tal como llegan.

        Raises:
            ValueError: Si la API no responde o devuelve un error.
        """
        try:
            response = requests.get(api_url, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as error:
            raise ValueError(
                f"No se pudo consultar la API: {error}"
            ) from error

    def __find_or_create_type(self, url: str, name: str) -> ExchangeRateType:
        """Busca el tipo de cotización de una casa o lo crea.

        Args:
            url (str): URL de la casa en la API.
            name (str): Nombre para el tipo si hay que crearlo.

        Returns:
            ExchangeRateType: El tipo encontrado o creado.
        """
        types = self.__types.read_all()
        for rate_type in types:
            if rate_type.description.split(";")[0].strip() == url:
                return rate_type
        next_id = max((rate_type.id for rate_type in types), default=0) + 1
        return self.__types.create(ExchangeRateType(next_id, name, url))


# Alias en español usados por la validación de la consigna.
ServicioGenero = GenreService
ServicioEditorial = PublisherService
ServicioMoneda = CurrencyService
ServicioTipoCotizacion = ExchangeRateTypeService
ServicioLibro = BookService
ServicioPrecio = PriceService
ServicioPrecioWeb = WebPriceService
ServicioStock = StockService
ServicioCotizacionDolar = DollarRateService
ServicioAuditoria = AuditService
