"""Interfaz interactiva de consola para administrar el catálogo."""

import abc
import datetime
from pathlib import Path
from typing import Generic, Iterable, Optional, TypeVar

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
from book_manager.services.services import (
    AuditService,
    BookService,
    CrudService,
    CurrencyService,
    DollarRateService,
    ExchangeRateTypeService,
    GenreService,
    PriceService,
    PublisherService,
    StockService,
    WebPriceService,
)

T = TypeVar("T", bound=BaseEntity)

# Archivo de exportación de precios por defecto.
DEFAULT_EXPORT_PATH = (
    Path(__file__).resolve().parent.parent / "exports" / "prices.csv"
)


def ask_text(message: str, allow_empty: bool = False) -> str:
    """Pide un texto por consola.

    Args:
        message (str): Mensaje que se muestra al usuario.
        allow_empty (bool): Si es True, acepta una respuesta vacía.

    Returns:
        str: El texto ingresado, sin espacios en los extremos.

    Raises:
        ValueError: Si el texto está vacío y no se permite.
    """
    value = input(message).strip()
    if not value and not allow_empty:
        raise ValueError("El valor no puede estar vacío.")
    return value


def ask_int(message: str) -> int:
    """Pide un número entero y repite la pregunta hasta que sea válido.

    Args:
        message (str): Mensaje que se muestra al usuario.

    Returns:
        int: El número ingresado.
    """
    while True:
        value = input(message).strip()
        try:
            return int(value)
        except ValueError:
            print("Ingresá un número entero válido.")


def ask_decimal(message: str) -> float:
    """Pide un número decimal; acepta coma o punto como separador.

    Args:
        message (str): Mensaje que se muestra al usuario.

    Returns:
        float: El número ingresado.

    Raises:
        ValueError: Si el valor no es numérico.
    """
    value = input(message).strip().replace(",", ".")
    try:
        return float(value)
    except ValueError:
        raise ValueError("Ingresá un número válido.")


def ask_date(message: str) -> datetime.date:
    """Pide una fecha en formato AAAA-MM-DD.

    Args:
        message (str): Mensaje que se muestra al usuario.

    Returns:
        datetime.date: La fecha ingresada.

    Raises:
        ValueError: Si la fecha no tiene el formato esperado.
    """
    value = input(message).strip()
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        raise ValueError("Usá el formato de fecha AAAA-MM-DD.")


def show_records(records: Iterable[object]) -> None:
    """Imprime un registro por línea o avisa que no hay registros.

    Args:
        records (Iterable[object]): Registros a mostrar.
    """
    records = list(records)
    if not records:
        print("No hay registros.")
        return
    for record in records:
        print(f"- {record}")


def format_amount(amount: Optional[float]) -> str:
    """Formatea un importe con dos decimales, o un guion si no hay.

    Args:
        amount (Optional[float]): Importe a mostrar.

    Returns:
        str: El importe formateado.
    """
    return "-" if amount is None else f"{amount:,.2f}"


def select_entity(service: CrudService[T], name: str) -> T:
    """Muestra las entidades de un servicio y pide elegir una por ID.

    Args:
        service (CrudService[T]): Servicio de la entidad.
        name (str): Nombre de la entidad, para los mensajes.

    Returns:
        T: La entidad elegida.

    Raises:
        ValueError: Si no hay registros o el ID no existe.
    """
    entities = service.read_all()
    if not entities:
        raise ValueError(f"No hay registros de {name}.")
    show_records(entities)
    entity_id = ask_int(f"ID de {name}: ")
    entity = service.read_by_id(entity_id)
    if entity is None:
        raise ValueError(f"No existe {name} con ID {entity_id}.")
    return entity


class Menu(abc.ABC):
    """Menú de consola con opciones numeradas y la opción 0 para volver."""

    def __init__(self, title: str) -> None:
        """Guarda el título del menú.

        Args:
            title (str): Título que se muestra en el encabezado.
        """
        self.__title: str = title

    @property
    def title(self) -> str:
        """Título del menú."""
        return self.__title

    @abc.abstractmethod
    def options(self) -> list[str]:
        """Devuelve los nombres de las opciones, numeradas desde 1."""

    @abc.abstractmethod
    def handle(self, option: int) -> None:
        """Ejecuta la opción elegida.

        Args:
            option (int): Número de opción elegido por el usuario.
        """

    def run(self) -> None:
        """Muestra el menú hasta que el usuario elige volver."""
        while True:
            print(f"\n--- {self.title} ---")
            for number, option in enumerate(self.options(), start=1):
                print(f"{number}. {option}")
            print("0. Volver")
            option = ask_int("Elegí una opción: ")
            if option == 0:
                return
            if not 1 <= option <= len(self.options()):
                print("Opción fuera de rango.")
                continue
            try:
                self.handle(option)
            except (TypeError, ValueError) as error:
                print(f"Operación no realizada: {error}")


class EntityMenu(Menu, Generic[T]):
    """Menú CRUD común para las entidades identificadas por ID."""

    def __init__(self, title: str, service: CrudService[T]) -> None:
        """Recibe el título y el servicio de la entidad.

        Args:
            title (str): Título del menú.
            service (CrudService[T]): Servicio de la entidad.
        """
        super().__init__(title)
        self.__service: CrudService[T] = service

    @property
    def service(self) -> CrudService[T]:
        """Servicio de la entidad que administra el menú."""
        return self.__service

    @abc.abstractmethod
    def build(self, entity_id: int) -> T:
        """Pide los datos por consola y arma una entidad validada.

        Args:
            entity_id (int): ID que tendrá la entidad.

        Returns:
            T: La entidad con los datos ingresados.
        """

    def options(self) -> list[str]:
        """Devuelve las cuatro operaciones CRUD."""
        return ["Listar", "Crear", "Modificar", "Eliminar"]

    def handle(self, option: int) -> None:
        """Ejecuta la operación CRUD elegida."""
        match option:
            case 1:
                show_records(self.__service.read_all())
            case 2:
                self.__create()
            case 3:
                self.__update()
            case 4:
                self.__delete()

    def __create(self) -> None:
        """Pide los datos de una entidad nueva y la registra."""
        self.__service.create(self.build(self.__service.next_id()))
        print("Registro creado.")

    def __update(self) -> None:
        """Elige una entidad, pide los datos nuevos y la modifica."""
        entity = select_entity(self.__service, "registro")
        self.__service.edit(entity, self.build(entity.id))
        print("Registro modificado.")

    def __delete(self) -> None:
        """Elige una entidad y la elimina."""
        entity = select_entity(self.__service, "registro")
        if self.__service.delete(entity.id):
            print("Registro eliminado.")
        else:
            print("No se encontró el registro.")


class GenreMenu(EntityMenu[Genre]):
    """Menú de géneros."""

    def __init__(self, service: GenreService) -> None:
        """Recibe el servicio de géneros."""
        super().__init__("Géneros", service)

    def build(self, entity_id: int) -> Genre:
        """Pide los datos de un género."""
        name = ask_text("Nombre: ")
        description = ask_text("Descripción (opcional): ", allow_empty=True)
        return Genre(entity_id, name, description)


class PublisherMenu(EntityMenu[Publisher]):
    """Menú de editoriales."""

    def __init__(self, service: PublisherService) -> None:
        """Recibe el servicio de editoriales."""
        super().__init__("Editoriales", service)

    def build(self, entity_id: int) -> Publisher:
        """Pide los datos de una editorial."""
        name = ask_text("Nombre: ")
        country = ask_text("País: ")
        contact = ask_text("Contacto (opcional): ", allow_empty=True)
        return Publisher(entity_id, name, country, contact)


class CurrencyMenu(EntityMenu[Currency]):
    """Menú de monedas."""

    def __init__(self, service: CurrencyService) -> None:
        """Recibe el servicio de monedas."""
        super().__init__("Monedas", service)

    def build(self, entity_id: int) -> Currency:
        """Pide los datos de una moneda."""
        code = ask_text("Código ISO de tres letras: ")
        name = ask_text("Nombre: ")
        symbol = ask_text("Símbolo: ")
        return Currency(entity_id, code, name, symbol)


class ExchangeRateTypeMenu(EntityMenu[ExchangeRateType]):
    """Menú de tipos de cotización."""

    def __init__(self, service: ExchangeRateTypeService) -> None:
        """Recibe el servicio de tipos de cotización."""
        super().__init__("Tipos de cotización", service)

    def build(self, entity_id: int) -> ExchangeRateType:
        """Pide los datos de un tipo de cotización."""
        name = ask_text("Nombre: ")
        description = ask_text("Descripción (opcional): ", allow_empty=True)
        return ExchangeRateType(entity_id, name, description)


class BookMenu(EntityMenu[Book]):
    """Menú de libros."""

    def __init__(
        self,
        service: BookService,
        publisher_service: PublisherService,
        genre_service: GenreService,
    ) -> None:
        """Recibe los servicios de libros, editoriales y géneros.

        Args:
            service (BookService): Servicio de libros.
            publisher_service (PublisherService): Para elegir la editorial.
            genre_service (GenreService): Para elegir el género.
        """
        super().__init__("Libros", service)
        self.__publishers: PublisherService = publisher_service
        self.__genres: GenreService = genre_service

    def build(self, entity_id: int) -> Book:
        """Pide los datos de un libro y su editorial y género."""
        isbn = ask_text("ISBN: ")
        title = ask_text("Título: ")
        author = ask_text("Autor: ")
        year = ask_int("Año de publicación: ")
        publisher = select_entity(self.__publishers, "editorial")
        genre = select_entity(self.__genres, "género")
        return Book(entity_id, isbn, title, author, year, publisher, genre)


class PriceMenu(EntityMenu[Price]):
    """Menú de precios, con la cotización de libros en pesos."""

    def __init__(
        self,
        service: PriceService,
        book_service: BookService,
        currency_service: CurrencyService,
        type_service: ExchangeRateTypeService,
        rate_service: DollarRateService,
    ) -> None:
        """Recibe los servicios que necesita para cargar y cotizar precios.

        Args:
            service (PriceService): Servicio de precios.
            book_service (BookService): Para elegir el libro.
            currency_service (CurrencyService): Para elegir la moneda.
            type_service (ExchangeRateTypeService): Para elegir el tipo.
            rate_service (DollarRateService): Para buscar la cotización.
        """
        super().__init__("Precios", service)
        self.__prices: PriceService = service
        self.__books: BookService = book_service
        self.__currencies: CurrencyService = currency_service
        self.__types: ExchangeRateTypeService = type_service
        self.__rates: DollarRateService = rate_service

    def build(self, entity_id: int) -> Price:
        """Pide el libro, la moneda y el importe de un precio."""
        book = select_entity(self.__books, "libro")
        currency = select_entity(self.__currencies, "moneda")
        amount = ask_decimal("Monto: ")
        return Price(entity_id, book, currency, amount)

    def options(self) -> list[str]:
        """Agrega la cotización y los listados a las opciones CRUD."""
        return super().options() + [
            "Cotizar un libro en pesos",
            "Lista de precios bimonetaria",
            "Exportar precios a CSV (todas las monedas)",
        ]

    def handle(self, option: int) -> None:
        """Ejecuta la opción elegida, incluidos cotización y listados."""
        match option:
            case 5:
                self.__quote_book()
            case 6:
                self.__show_bimonetary_list()
            case 7:
                self.__export_prices()
            case _:
                super().handle(option)

    def __select_rate(self) -> DollarRate:
        """Pide un tipo de cotización y devuelve su valor más reciente."""
        rate_type = select_entity(self.__types, "tipo de cotización")
        rate = self.__rates.read_latest_by_type(rate_type.id)
        if rate is None:
            raise ValueError(f"No hay cotizaciones para {rate_type.name}.")
        return rate

    def __show_bimonetary_list(self) -> None:
        """Muestra el precio de cada libro en pesos y en otra moneda."""
        currency = select_entity(self.__currencies, "moneda")
        rate = self.__select_rate()
        rows = self.__prices.bimonetary_list(currency.code, rate)
        print(f"\nCotización usada: {rate}")
        print(f"{'Libro':<40} {'ARS':>14} {currency.code:>14}")
        for book, pesos, other in rows:
            print(
                f"{book.title[:40]:<40} {format_amount(pesos):>14} "
                f"{format_amount(other):>14}"
            )

    def __export_prices(self) -> None:
        """Exporta a CSV los precios de los libros en todas las monedas."""
        rate = self.__select_rate()
        path = ask_text(
            f"Archivo CSV (Enter para {DEFAULT_EXPORT_PATH}): ",
            allow_empty=True,
        )
        target = Path(path) if path else DEFAULT_EXPORT_PATH
        count = self.__prices.export_csv(target, rate)
        print(f"Se exportaron {count} libros a {target}.")

    def __quote_book(self) -> None:
        """Cotiza en pesos el precio en dólares de un libro."""
        book = select_entity(self.__books, "libro")
        rate = self.__select_rate()
        pesos = self.__prices.quote_in_pesos(book.id, rate)
        print(f"{book.title}")
        print(f"Cotización usada: {rate}")
        print(f"Precio en pesos: $ {pesos:,.2f}")


class StockMenu(Menu):
    """Menú de stock, identificado por el ID del libro."""

    def __init__(
        self, service: StockService, book_service: BookService
    ) -> None:
        """Recibe los servicios de stock y de libros.

        Args:
            service (StockService): Servicio de stock.
            book_service (BookService): Para elegir el libro.
        """
        super().__init__("Stock")
        self.__stocks: StockService = service
        self.__books: BookService = book_service

    def options(self) -> list[str]:
        """Devuelve las operaciones CRUD y los movimientos de stock."""
        return [
            "Listar",
            "Crear",
            "Modificar cantidad",
            "Eliminar",
            "Ingresar unidades",
            "Retirar unidades",
        ]

    def handle(self, option: int) -> None:
        """Ejecuta la operación de stock elegida."""
        match option:
            case 1:
                show_records(self.__stocks.read_all())
            case 2:
                self.__create()
            case 3:
                stock = self.__select_stock()
                quantity = ask_int("Nueva cantidad: ")
                self.__stocks.set_quantity(stock.book_id, quantity)
                print("Stock modificado.")
            case 4:
                self.__delete()
            case 5:
                stock = self.__select_stock()
                units = ask_int("Unidades a ingresar: ")
                print(self.__stocks.add_units(stock.book_id, units))
            case 6:
                stock = self.__select_stock()
                units = ask_int("Unidades a retirar: ")
                print(self.__stocks.remove_units(stock.book_id, units))

    def __create(self) -> None:
        """Registra el stock inicial de un libro."""
        book = select_entity(self.__books, "libro")
        quantity = ask_int("Cantidad inicial: ")
        self.__stocks.create(Stock(book, quantity))
        print("Stock creado.")

    def __delete(self) -> None:
        """Elimina el stock de un libro."""
        stock = self.__select_stock()
        if self.__stocks.delete(stock.book_id):
            print("Stock eliminado.")
        else:
            print("No se encontró el stock.")

    def __select_stock(self) -> Stock:
        """Muestra el stock y pide elegir uno por ID de libro."""
        stocks = self.__stocks.read_all()
        if not stocks:
            raise ValueError("No hay registros de stock.")
        show_records(stocks)
        book_id = ask_int("ID del libro: ")
        stock = self.__stocks.read_by_book(book_id)
        if stock is None:
            raise ValueError(f"No hay stock para el libro con ID {book_id}.")
        return stock


class DollarRateMenu(Menu):
    """Menú de cotizaciones, identificadas por tipo y fecha."""

    def __init__(
        self, service: DollarRateService, type_service: ExchangeRateTypeService
    ) -> None:
        """Recibe los servicios de cotizaciones y de tipos.

        Args:
            service (DollarRateService): Servicio de cotizaciones.
            type_service (ExchangeRateTypeService): Para elegir el tipo.
        """
        super().__init__("Cotizaciones del dólar")
        self.__rates: DollarRateService = service
        self.__types: ExchangeRateTypeService = type_service

    def options(self) -> list[str]:
        """Devuelve las operaciones CRUD y el histórico por tipo."""
        return [
            "Listar",
            "Crear",
            "Modificar",
            "Eliminar",
            "Histórico por tipo",
            "Obtener cotizaciones por API",
        ]

    def handle(self, option: int) -> None:
        """Ejecuta la operación elegida sobre las cotizaciones."""
        match option:
            case 6:
                rates = self.__rates.fetch_rates()
                show_records(rates)
                print(f"Se registraron {len(rates)} cotizaciones.")
            case 1:
                show_records(self.__rates.read_all())
            case 2:
                self.__create()
            case 3:
                self.__update()
            case 4:
                self.__delete()
            case 5:
                rate_type = select_entity(self.__types, "tipo de cotización")
                show_records(self.__rates.read_history_by_type(rate_type.id))

    def __create(self) -> None:
        """Pide los datos de una cotización nueva y la registra."""
        rate_type = select_entity(self.__types, "tipo de cotización")
        date = ask_date("Fecha (AAAA-MM-DD): ")
        buy = ask_decimal("Valor de compra: ")
        sell = ask_decimal("Valor de venta: ")
        self.__rates.create(DollarRate(rate_type, date, buy, sell))
        print("Cotización creada.")

    def __update(self) -> None:
        """Modifica compra y venta de una cotización existente."""
        rate = self.__select_rate()
        buy = ask_decimal("Nuevo valor de compra: ")
        sell = ask_decimal("Nuevo valor de venta: ")
        self.__rates.update_values(rate.rate_type_id, rate.date, buy, sell)
        print("Cotización modificada.")

    def __delete(self) -> None:
        """Elimina una cotización."""
        rate = self.__select_rate()
        if self.__rates.delete(rate.rate_type_id, rate.date):
            print("Cotización eliminada.")
        else:
            print("No se encontró la cotización.")

    def __select_rate(self) -> DollarRate:
        """Pide tipo y fecha y devuelve la cotización correspondiente."""
        rate_type = select_entity(self.__types, "tipo de cotización")
        date = ask_date("Fecha (AAAA-MM-DD): ")
        rate = self.__rates.read_by_type_and_date(rate_type.id, date)
        if rate is None:
            raise ValueError("No existe una cotización para ese tipo y fecha.")
        return rate


class WebMenu(Menu):
    """Menú de precios web: scraping, reporte e historial de auditoría."""

    # Cantidad de auditorías que se muestran si el usuario no indica otra.
    DEFAULT_HISTORY_SIZE: int = 20

    def __init__(
        self, web_price_service: WebPriceService, audit_service: AuditService
    ) -> None:
        """Recibe los servicios de precios web y de auditoría.

        Args:
            web_price_service (WebPriceService): Scraping y reporte.
            audit_service (AuditService): Historial de auditoría.
        """
        super().__init__("Precios web y auditoría")
        self.__web_prices: WebPriceService = web_price_service
        self.__audits: AuditService = audit_service

    def options(self) -> list[str]:
        """Devuelve las operaciones de scraping, reporte e historial."""
        return [
            "Ejecutar scraping",
            "Generar reporte",
            "Ver historial de auditoría",
        ]

    def handle(self, option: int) -> None:
        """Ejecuta la operación elegida."""
        match option:
            case 1:
                self.__run_scraping()
            case 2:
                path = self.__web_prices.export_report()
                print(f"Reporte generado en {path}.")
            case 3:
                self.__show_history()

    def __run_scraping(self) -> None:
        """Pide el porcentaje de diferencia y ejecuta el scraping."""
        threshold = ask_decimal("Diferencia de precio para alertar (%): ")
        self.__web_prices.validate_threshold(threshold)
        before = len(self.__web_prices.read_all())
        print("Ejecutando el scraping, puede tardar unos minutos...")
        alerts_path = self.__web_prices.run_scraper(threshold)
        saved = len(self.__web_prices.read_all()) - before
        print(f"Se guardaron {saved} precios web.")
        print(f"Archivo de alertas: {alerts_path}")

    def __show_history(self) -> None:
        """Muestra las auditorías, de la más reciente a la más antigua."""
        text = ask_text(
            f"Cantidad de registros (Enter para "
            f"{self.DEFAULT_HISTORY_SIZE}, 0 para todos): ",
            allow_empty=True,
        )
        try:
            limit = int(text) if text else self.DEFAULT_HISTORY_SIZE
        except ValueError:
            raise ValueError("Ingresá un número entero válido.")
        if limit < 0:
            raise ValueError("La cantidad no puede ser negativa.")
        audits = sorted(
            self.__audits.read_all(),
            key=lambda audit: (audit.date, audit.id),
            reverse=True,
        )
        if limit:
            audits = audits[:limit]
        if not audits:
            print("No hay registros.")
        for audit in audits:
            print(
                f"{audit.date:%d/%m/%Y %H:%M:%S} | {audit.action} | "
                f"{audit.details}"
            )


class Console:
    """Menú principal: agrupa los menús de cada entidad."""

    def __init__(self, menus: list[Menu]) -> None:
        """Recibe los menús que se ofrecen en la pantalla principal.

        Args:
            menus (list[Menu]): Menús de cada entidad.
        """
        self.__menus: list[Menu] = menus

    def run(self) -> None:
        """Ejecuta el menú principal hasta que el usuario sale."""
        while True:
            print("\n=== BOOK MANAGER ===")
            for number, menu in enumerate(self.__menus, start=1):
                print(f"{number}. {menu.title}")
            print("0. Salir")
            option = ask_int("Elegí una opción: ")
            if option == 0:
                print("Fin del programa.")
                return
            if not 1 <= option <= len(self.__menus):
                print("Opción fuera de rango.")
                continue
            self.__menus[option - 1].run()
