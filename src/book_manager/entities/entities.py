"""Entidades del dominio del sistema de gestión de la librería."""

import abc
import datetime
from typing import Any


def _validate_text(value: str, field: str) -> str:
    """Valida que el valor sea un texto no vacío y lo devuelve sin espacios.

    Args:
        value (str): Texto a validar.
        field (str): Nombre del campo, usado en el mensaje de error.

    Returns:
        str: El texto sin espacios en los extremos.

    Raises:
        ValueError: Si el valor no es un texto o está vacío.
    """
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"El campo '{field}' no puede estar vacío.")
    return value.strip()


def _validate_optional_text(value: str) -> str:
    """Devuelve el texto sin espacios o una cadena vacía si no hay valor.

    Args:
        value (str): Texto opcional.

    Returns:
        str: El texto limpio o una cadena vacía.
    """
    return value.strip() if value else ""


def _validate_positive_int(value: int, field: str) -> int:
    """Valida que el valor sea un entero mayor a cero.

    Args:
        value (int): Número a validar.
        field (str): Nombre del campo, usado en el mensaje de error.

    Returns:
        int: El mismo número validado.

    Raises:
        ValueError: Si no es un entero positivo.
    """
    if not isinstance(value, int) or value <= 0:
        raise ValueError(f"El campo '{field}' debe ser un entero mayor a 0.")
    return value


def _validate_amount(value: float, field: str) -> float:
    """Valida que el valor sea un número mayor o igual a cero.

    Args:
        value (float): Importe a validar.
        field (str): Nombre del campo, usado en el mensaje de error.

    Returns:
        float: El importe redondeado a dos decimales.

    Raises:
        ValueError: Si no es un número o es negativo.
    """
    if not isinstance(value, (int, float)) or value < 0:
        raise ValueError(f"El campo '{field}' debe ser un número >= 0.")
    return round(float(value), 2)


class BaseEntity(abc.ABC):
    """Clase base abstracta para las entidades identificadas por un ID."""

    def __init__(self, id_: int) -> None:
        """Inicializa la entidad con su ID, que no puede modificarse luego.

        Args:
            id_ (int): Identificador único de la entidad.
        """
        self.__id: int = _validate_positive_int(id_, "id")

    @property
    def id(self) -> int:
        """Identificador único de la entidad (solo lectura)."""
        return self.__id

    @abc.abstractmethod
    def to_dict(self) -> dict[str, Any]:
        """Devuelve la entidad como diccionario, con las relaciones por ID."""

    @abc.abstractmethod
    def update_from(self, other: "BaseEntity") -> None:
        """Copia los datos editables de otra entidad del mismo tipo.

        Permite modificar el objeto existente en lugar de reemplazarlo, así
        las demás entidades que lo referencian ven el cambio.

        Args:
            other (BaseEntity): Entidad ya validada con los nuevos datos.
        """


class Genre(BaseEntity):
    """Categoría literaria a la que pertenece un libro."""

    def __init__(self, id_: int, name: str, description: str = "") -> None:
        """Crea un género.

        Args:
            id_ (int): Identificador del género.
            name (str): Nombre del género.
            description (str): Descripción opcional.
        """
        super().__init__(id_)
        self.name = name
        self.description = description

    @property
    def name(self) -> str:
        """Nombre del género (novela, ensayo, infantil, etc.)."""
        return self.__name

    @name.setter
    def name(self, value: str) -> None:
        """Valida y asigna el nombre."""
        self.__name: str = _validate_text(value, "name")

    @property
    def description(self) -> str:
        """Descripción breve del género."""
        return self.__description

    @description.setter
    def description(self, value: str) -> None:
        """Asigna la descripción opcional."""
        self.__description: str = _validate_optional_text(value)

    def to_dict(self) -> dict[str, Any]:
        """Devuelve el género como diccionario."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
        }

    def update_from(self, other: "Genre") -> None:
        """Copia nombre y descripción de otro género."""
        self.name = other.name
        self.description = other.description

    def __str__(self) -> str:
        """Representación legible del género."""
        return f"[{self.id}] {self.name}"


class Publisher(BaseEntity):
    """Editorial o distribuidora que provee los libros a la librería."""

    def __init__(
        self, id_: int, name: str, country: str, contact: str = ""
    ) -> None:
        """Crea una editorial.

        Args:
            id_ (int): Identificador de la editorial.
            name (str): Nombre de la editorial.
            country (str): País de origen.
            contact (str): Email o teléfono de contacto, opcional.
        """
        super().__init__(id_)
        self.name = name
        self.country = country
        self.contact = contact

    @property
    def name(self) -> str:
        """Nombre de la editorial."""
        return self.__name

    @name.setter
    def name(self, value: str) -> None:
        """Valida y asigna el nombre."""
        self.__name: str = _validate_text(value, "name")

    @property
    def country(self) -> str:
        """País de origen de la editorial."""
        return self.__country

    @country.setter
    def country(self, value: str) -> None:
        """Valida y asigna el país."""
        self.__country: str = _validate_text(value, "country")

    @property
    def contact(self) -> str:
        """Email o teléfono de contacto del proveedor."""
        return self.__contact

    @contact.setter
    def contact(self, value: str) -> None:
        """Asigna el contacto opcional."""
        self.__contact: str = _validate_optional_text(value)

    def to_dict(self) -> dict[str, Any]:
        """Devuelve la editorial como diccionario."""
        return {
            "id": self.id,
            "name": self.name,
            "country": self.country,
            "contact": self.contact,
        }

    def update_from(self, other: "Publisher") -> None:
        """Copia nombre, país y contacto de otra editorial."""
        self.name = other.name
        self.country = other.country
        self.contact = other.contact

    def __str__(self) -> str:
        """Representación legible de la editorial."""
        return f"[{self.id}] {self.name} ({self.country})"


class Currency(BaseEntity):
    """Moneda en la que se puede expresar un precio (ARS, USD, etc.)."""

    def __init__(self, id_: int, code: str, name: str, symbol: str) -> None:
        """Crea una moneda.

        Args:
            id_ (int): Identificador de la moneda.
            code (str): Código ISO 4217 de tres letras.
            name (str): Nombre de la moneda.
            symbol (str): Símbolo con el que se muestra.
        """
        super().__init__(id_)
        self.code = code
        self.name = name
        self.symbol = symbol

    @property
    def code(self) -> str:
        """Código ISO 4217 de la moneda, por ejemplo ARS o USD."""
        return self.__code

    @code.setter
    def code(self, value: str) -> None:
        """Valida que el código tenga tres letras y lo guarda en mayúsculas."""
        code = _validate_text(value, "code").upper()
        if len(code) != 3 or not code.isalpha():
            raise ValueError("El código de moneda debe tener 3 letras (USD).")
        self.__code: str = code

    @property
    def name(self) -> str:
        """Nombre de la moneda."""
        return self.__name

    @name.setter
    def name(self, value: str) -> None:
        """Valida y asigna el nombre."""
        self.__name: str = _validate_text(value, "name")

    @property
    def symbol(self) -> str:
        """Símbolo con el que se muestra la moneda, por ejemplo $ o U$s."""
        return self.__symbol

    @symbol.setter
    def symbol(self, value: str) -> None:
        """Valida y asigna el símbolo."""
        self.__symbol: str = _validate_text(value, "symbol")

    def to_dict(self) -> dict[str, Any]:
        """Devuelve la moneda como diccionario."""
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "symbol": self.symbol,
        }

    def update_from(self, other: "Currency") -> None:
        """Copia código, nombre y símbolo de otra moneda."""
        self.code = other.code
        self.name = other.name
        self.symbol = other.symbol

    def __str__(self) -> str:
        """Representación legible de la moneda."""
        return f"[{self.id}] {self.code} - {self.name} ({self.symbol})"


class ExchangeRateType(BaseEntity):
    """Tipo de cotización del dólar (Oficial, Blue, MEP, etc.)."""

    def __init__(self, id_: int, name: str, description: str = "") -> None:
        """Crea un tipo de cotización.

        Args:
            id_ (int): Identificador del tipo.
            name (str): Nombre del tipo de cotización.
            description (str): Descripción opcional, por ejemplo la fuente.
        """
        super().__init__(id_)
        self.name = name
        self.description = description

    @property
    def name(self) -> str:
        """Nombre del tipo de cotización."""
        return self.__name

    @name.setter
    def name(self, value: str) -> None:
        """Valida y asigna el nombre."""
        self.__name: str = _validate_text(value, "name")

    @property
    def description(self) -> str:
        """Descripción breve del tipo de cotización."""
        return self.__description

    @description.setter
    def description(self, value: str) -> None:
        """Asigna la descripción opcional."""
        self.__description: str = _validate_optional_text(value)

    def to_dict(self) -> dict[str, Any]:
        """Devuelve el tipo de cotización como diccionario."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
        }

    def update_from(self, other: "ExchangeRateType") -> None:
        """Copia nombre y descripción de otro tipo de cotización."""
        self.name = other.name
        self.description = other.description

    def __str__(self) -> str:
        """Representación legible del tipo de cotización."""
        return f"[{self.id}] {self.name}"


class Book(BaseEntity):
    """Título del catálogo de la librería."""

    def __init__(
        self,
        id_: int,
        isbn: str,
        title: str,
        author: str,
        publication_year: int,
        publisher: Publisher,
        genre: Genre,
    ) -> None:
        """Crea un libro relacionado con su editorial y su género.

        Args:
            id_ (int): Identificador del libro.
            isbn (str): ISBN de 10 o 13 dígitos.
            title (str): Título del libro.
            author (str): Autor o autores.
            publication_year (int): Año de publicación.
            publisher (Publisher): Editorial que provee el libro.
            genre (Genre): Género literario.
        """
        super().__init__(id_)
        self.isbn = isbn
        self.title = title
        self.author = author
        self.publication_year = publication_year
        self.publisher = publisher
        self.genre = genre

    @property
    def isbn(self) -> str:
        """ISBN del libro, de 10 o 13 caracteres, sin guiones."""
        return self.__isbn

    @isbn.setter
    def isbn(self, value: str) -> None:
        """Normaliza el ISBN y valida su formato."""
        isbn = _validate_text(value, "isbn")
        isbn = isbn.replace("-", "").replace(" ", "").upper()
        body, check_digit = isbn[:-1], isbn[-1:]
        valid_check = check_digit.isdigit() or (
            len(isbn) == 10 and check_digit == "X"
        )
        if len(isbn) not in (10, 13) or not body.isdigit() or not valid_check:
            raise ValueError("El ISBN debe tener 10 o 13 dígitos.")
        self.__isbn: str = isbn

    @property
    def title(self) -> str:
        """Título del libro."""
        return self.__title

    @title.setter
    def title(self, value: str) -> None:
        """Valida y asigna el título."""
        self.__title: str = _validate_text(value, "title")

    @property
    def author(self) -> str:
        """Autor o autores del libro."""
        return self.__author

    @author.setter
    def author(self, value: str) -> None:
        """Valida y asigna el autor."""
        self.__author: str = _validate_text(value, "author")

    @property
    def publication_year(self) -> int:
        """Año de publicación, entre 1450 y el año actual."""
        return self.__publication_year

    @publication_year.setter
    def publication_year(self, value: int) -> None:
        """Valida que el año esté entre 1450 y el año actual."""
        current_year = datetime.date.today().year
        if not isinstance(value, int) or not 1450 <= value <= current_year:
            raise ValueError(
                f"El año de publicación debe estar entre 1450 y "
                f"{current_year}."
            )
        self.__publication_year: int = value

    @property
    def publisher(self) -> Publisher:
        """Editorial que provee el libro."""
        return self.__publisher

    @publisher.setter
    def publisher(self, value: Publisher) -> None:
        """Valida que la editorial sea un objeto Publisher."""
        if not isinstance(value, Publisher):
            raise TypeError("La editorial debe ser un objeto Publisher.")
        self.__publisher: Publisher = value

    @property
    def genre(self) -> Genre:
        """Género literario del libro."""
        return self.__genre

    @genre.setter
    def genre(self, value: Genre) -> None:
        """Valida que el género sea un objeto Genre."""
        if not isinstance(value, Genre):
            raise TypeError("El género debe ser un objeto Genre.")
        self.__genre: Genre = value

    def to_dict(self) -> dict[str, Any]:
        """Devuelve el libro como diccionario, con relaciones por ID."""
        return {
            "id": self.id,
            "isbn": self.isbn,
            "title": self.title,
            "author": self.author,
            "publication_year": self.publication_year,
            "publisher_id": self.publisher.id,
            "genre_id": self.genre.id,
        }

    def update_from(self, other: "Book") -> None:
        """Copia todos los datos editables de otro libro."""
        self.isbn = other.isbn
        self.title = other.title
        self.author = other.author
        self.publication_year = other.publication_year
        self.publisher = other.publisher
        self.genre = other.genre

    def __str__(self) -> str:
        """Representación legible del libro."""
        return (
            f"[{self.id}] {self.title} - {self.author} "
            f"({self.publisher.name})"
        )


class Price(BaseEntity):
    """Valor monetario de un libro expresado en una moneda determinada."""

    def __init__(
        self, id_: int, book: Book, currency: Currency, amount: float
    ) -> None:
        """Crea un precio para un libro en una moneda.

        Args:
            id_ (int): Identificador del precio.
            book (Book): Libro al que corresponde.
            currency (Currency): Moneda del precio.
            amount (float): Importe, mayor o igual a cero.
        """
        super().__init__(id_)
        self.book = book
        self.currency = currency
        self.amount = amount

    @property
    def book(self) -> Book:
        """Libro al que corresponde el precio."""
        return self.__book

    @book.setter
    def book(self, value: Book) -> None:
        """Valida que el libro sea un objeto Book."""
        if not isinstance(value, Book):
            raise TypeError("El libro debe ser un objeto Book.")
        self.__book: Book = value

    @property
    def currency(self) -> Currency:
        """Moneda en la que está expresado el precio."""
        return self.__currency

    @currency.setter
    def currency(self, value: Currency) -> None:
        """Valida que la moneda sea un objeto Currency."""
        if not isinstance(value, Currency):
            raise TypeError("La moneda debe ser un objeto Currency.")
        self.__currency: Currency = value

    @property
    def amount(self) -> float:
        """Importe del precio, redondeado a dos decimales."""
        return self.__amount

    @amount.setter
    def amount(self, value: float) -> None:
        """Valida y asigna el importe."""
        self.__amount: float = _validate_amount(value, "amount")

    def to_dict(self) -> dict[str, Any]:
        """Devuelve el precio como diccionario, con libro y moneda por ID."""
        return {
            "id": self.id,
            "book_id": self.book.id,
            "currency_id": self.currency.id,
            "amount": self.amount,
        }

    def update_from(self, other: "Price") -> None:
        """Copia libro, moneda e importe de otro precio."""
        self.book = other.book
        self.currency = other.currency
        self.amount = other.amount

    def __str__(self) -> str:
        """Representación legible del precio."""
        return (
            f"[{self.id}] {self.book.title}: "
            f"{self.currency.symbol} {self.amount:,.2f}"
        )


class WebPrice(BaseEntity):
    """Datos de un libro obtenidos del sitio web de Cúspide."""

    def __init__(
        self,
        id_: int,
        book: Book,
        price: float,
        price_usd: float,
        image_url: str,
        payment_methods: str,
        description: str,
        url: str,
        extracted_at: datetime.datetime,
    ) -> None:
        """Crea el registro de lo extraído de la web para un libro.

        Args:
            id_ (int): Identificador del registro.
            book (Book): Libro del catálogo al que corresponde.
            price (float): Precio en pesos publicado en la web.
            price_usd (float): Precio en dólares, 0 si la web no lo muestra.
            image_url (str): URL de la imagen de la tapa.
            payment_methods (str): Formas de pago separadas por "; ".
            description (str): Descripción detallada del libro.
            url (str): URL de la página del producto.
            extracted_at (datetime.datetime): Fecha y hora de la extracción.
        """
        super().__init__(id_)
        self.book = book
        self.price = price
        self.price_usd = price_usd
        self.image_url = image_url
        self.payment_methods = payment_methods
        self.description = description
        self.url = url
        self.extracted_at = extracted_at

    @property
    def book(self) -> Book:
        """Libro del catálogo al que corresponde el precio web."""
        return self.__book

    @book.setter
    def book(self, value: Book) -> None:
        """Valida que el libro sea un objeto Book."""
        if not isinstance(value, Book):
            raise TypeError("El libro debe ser un objeto Book.")
        self.__book: Book = value

    @property
    def price(self) -> float:
        """Precio en pesos publicado en la web."""
        return self.__price

    @price.setter
    def price(self, value: float) -> None:
        """Valida y asigna el precio en pesos."""
        self.__price: float = _validate_amount(value, "price")

    @property
    def price_usd(self) -> float:
        """Precio en dólares publicado en la web (0 si no se muestra)."""
        return self.__price_usd

    @price_usd.setter
    def price_usd(self, value: float) -> None:
        """Valida y asigna el precio en dólares."""
        self.__price_usd: float = _validate_amount(value, "price_usd")

    @property
    def image_url(self) -> str:
        """URL de la imagen de la tapa."""
        return self.__image_url

    @image_url.setter
    def image_url(self, value: str) -> None:
        """Asigna la URL de la imagen, que puede faltar."""
        self.__image_url: str = _validate_optional_text(value)

    @property
    def payment_methods(self) -> str:
        """Formas de pago, separadas por punto y coma."""
        return self.__payment_methods

    @payment_methods.setter
    def payment_methods(self, value: str) -> None:
        """Asigna las formas de pago, que pueden faltar."""
        self.__payment_methods: str = _validate_optional_text(value)

    @property
    def description(self) -> str:
        """Descripción detallada del libro."""
        return self.__description

    @description.setter
    def description(self, value: str) -> None:
        """Asigna la descripción, que puede faltar."""
        self.__description: str = _validate_optional_text(value)

    @property
    def url(self) -> str:
        """URL de la página del producto."""
        return self.__url

    @url.setter
    def url(self, value: str) -> None:
        """Valida y asigna la URL del producto."""
        self.__url: str = _validate_text(value, "url")

    @property
    def extracted_at(self) -> datetime.datetime:
        """Fecha y hora en que se extrajeron los datos."""
        return self.__extracted_at

    @extracted_at.setter
    def extracted_at(self, value: datetime.datetime) -> None:
        """Valida que la fecha de extracción sea un datetime."""
        if not isinstance(value, datetime.datetime):
            raise TypeError("La fecha debe ser un objeto datetime.")
        self.__extracted_at: datetime.datetime = value

    def to_dict(self) -> dict[str, Any]:
        """Devuelve el registro como diccionario, con el libro por ID."""
        return {
            "id": self.id,
            "book_id": self.book.id,
            "price": self.price,
            "price_usd": self.price_usd,
            "image_url": self.image_url,
            "payment_methods": self.payment_methods,
            "description": self.description,
            "url": self.url,
            "extracted_at": self.extracted_at,
        }

    def update_from(self, other: "WebPrice") -> None:
        """Copia todos los datos editables de otro registro web."""
        self.book = other.book
        self.price = other.price
        self.price_usd = other.price_usd
        self.image_url = other.image_url
        self.payment_methods = other.payment_methods
        self.description = other.description
        self.url = other.url
        self.extracted_at = other.extracted_at

    def __str__(self) -> str:
        """Representación legible del precio web."""
        return (
            f"[{self.id}] {self.book.title}: $ {self.price:,.2f} "
            f"(U$s {self.price_usd:,.2f}) - {self.extracted_at:%d/%m/%Y}"
        )


class Audit(BaseEntity):
    """Registro de una operación realizada en el sistema."""

    def __init__(
        self,
        id_: int,
        action: str,
        date: datetime.datetime,
        details: str = "",
    ) -> None:
        """Crea un registro de auditoría.

        Args:
            id_ (int): Identificador del registro.
            action (str): Acción realizada (por ejemplo, "Crear libro").
            date (datetime.datetime): Fecha y hora de la operación.
            details (str): Detalle de la operación, opcional.
        """
        super().__init__(id_)
        self.action = action
        self.date = date
        self.details = details

    @property
    def action(self) -> str:
        """Acción realizada en el sistema."""
        return self.__action

    @action.setter
    def action(self, value: str) -> None:
        """Valida y asigna la acción."""
        self.__action: str = _validate_text(value, "action")

    @property
    def date(self) -> datetime.datetime:
        """Fecha y hora en que se realizó la operación."""
        return self.__date

    @date.setter
    def date(self, value: datetime.datetime) -> None:
        """Valida que la fecha sea un datetime."""
        if not isinstance(value, datetime.datetime):
            raise TypeError("La fecha debe ser un objeto datetime.")
        self.__date: datetime.datetime = value

    @property
    def details(self) -> str:
        """Detalle de la operación."""
        return self.__details

    @details.setter
    def details(self, value: str) -> None:
        """Asigna el detalle, que puede faltar."""
        self.__details: str = _validate_optional_text(value)

    def to_dict(self) -> dict[str, Any]:
        """Devuelve el registro de auditoría como diccionario."""
        return {
            "id": self.id,
            "action": self.action,
            "date": self.date,
            "details": self.details,
        }

    def update_from(self, other: "Audit") -> None:
        """Copia acción, fecha y detalle de otro registro."""
        self.action = other.action
        self.date = other.date
        self.details = other.details

    def __str__(self) -> str:
        """Representación legible del registro de auditoría."""
        text = f"[{self.id}] {self.date:%d/%m/%Y %H:%M:%S} - {self.action}"
        return f"{text}: {self.details}" if self.details else text


class Stock:
    """Cantidad disponible de un libro. Se identifica por el libro."""

    def __init__(self, book: Book, quantity: int = 0) -> None:
        """Crea el registro de stock de un libro.

        Args:
            book (Book): Libro al que corresponde el stock.
            quantity (int): Unidades disponibles, no negativas.
        """
        if not isinstance(book, Book):
            raise TypeError("El libro debe ser un objeto Book.")
        self.__book: Book = book
        self.quantity = quantity

    @property
    def book(self) -> Book:
        """Libro al que corresponde el stock (solo lectura)."""
        return self.__book

    @property
    def book_id(self) -> int:
        """ID del libro, usado como clave del stock."""
        return self.__book.id

    @property
    def quantity(self) -> int:
        """Unidades disponibles, nunca negativas."""
        return self.__quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        """Valida que la cantidad sea un entero mayor o igual a cero."""
        if not isinstance(value, int) or value < 0:
            raise ValueError("La cantidad debe ser un entero >= 0.")
        self.__quantity: int = value

    def add_units(self, units: int) -> None:
        """Suma unidades al stock.

        Args:
            units (int): Unidades a ingresar, mayor a cero.
        """
        units = _validate_positive_int(units, "units")
        self.quantity = self.__quantity + units

    def remove_units(self, units: int) -> None:
        """Descuenta unidades si hay disponibilidad suficiente.

        Args:
            units (int): Unidades a retirar, mayor a cero.

        Raises:
            ValueError: Si no hay stock suficiente.
        """
        units = _validate_positive_int(units, "units")
        if units > self.__quantity:
            raise ValueError(
                f"Stock insuficiente: hay {self.__quantity} unidades."
            )
        self.quantity = self.__quantity - units

    def to_dict(self) -> dict[str, Any]:
        """Devuelve el stock como diccionario."""
        return {"book_id": self.book_id, "quantity": self.quantity}

    def __str__(self) -> str:
        """Representación legible del stock."""
        return f"[{self.book_id}] {self.book.title}: {self.quantity} unidades"


class DollarRate:
    """Registro histórico de la cotización del dólar para un tipo y fecha."""

    def __init__(
        self,
        rate_type: ExchangeRateType,
        date: datetime.date,
        buy: float,
        sell: float,
    ) -> None:
        """Crea una cotización. Tipo y fecha la identifican y no cambian.

        Args:
            rate_type (ExchangeRateType): Tipo de cotización.
            date (datetime.date): Fecha de la cotización.
            buy (float): Valor de compra en pesos.
            sell (float): Valor de venta en pesos.
        """
        if not isinstance(rate_type, ExchangeRateType):
            raise TypeError("El tipo debe ser un objeto ExchangeRateType.")
        if not isinstance(date, datetime.date):
            raise TypeError("La fecha debe ser un objeto datetime.date.")
        self.__rate_type: ExchangeRateType = rate_type
        self.__date: datetime.date = date
        self.update_values(buy, sell)

    @property
    def rate_type(self) -> ExchangeRateType:
        """Tipo de cotización (solo lectura)."""
        return self.__rate_type

    @property
    def rate_type_id(self) -> int:
        """ID del tipo de cotización."""
        return self.__rate_type.id

    @property
    def date(self) -> datetime.date:
        """Fecha de la cotización (solo lectura)."""
        return self.__date

    @property
    def buy(self) -> float:
        """Valor de compra en pesos."""
        return self.__buy

    @property
    def sell(self) -> float:
        """Valor de venta en pesos."""
        return self.__sell

    def update_values(self, buy: float, sell: float) -> None:
        """Actualiza compra y venta juntos.

        Args:
            buy (float): Nuevo valor de compra.
            sell (float): Nuevo valor de venta.

        Raises:
            ValueError: Si la venta es menor que la compra.
        """
        buy = _validate_amount(buy, "buy")
        sell = _validate_amount(sell, "sell")
        if sell < buy:
            raise ValueError("La venta no puede ser menor que la compra.")
        self.__buy: float = buy
        self.__sell: float = sell

    def to_dict(self) -> dict[str, Any]:
        """Devuelve la cotización como diccionario, con la fecha en ISO."""
        return {
            "rate_type_id": self.rate_type_id,
            "date": self.date.isoformat(),
            "buy": self.buy,
            "sell": self.sell,
        }

    def __str__(self) -> str:
        """Representación legible de la cotización."""
        return (
            f"Dólar {self.rate_type.name} {self.date:%d/%m/%Y}: "
            f"compra $ {self.buy:,.2f} / venta $ {self.sell:,.2f}"
        )
