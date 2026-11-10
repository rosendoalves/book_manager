"""Punto de entrada de Book Manager."""

from pathlib import Path
from typing import Any, Optional

from sqlalchemy import func, select

from book_manager.database.connection import DatabaseConnection
from book_manager.migrations.migrations import (
    DEFAULT_SQL_DIR,
    load_from_sql,
    migrate_data,
)
from book_manager.models.models import GenreModel, create_tables
from book_manager.preload_data.preload_data import load_initial_data
from book_manager.repositories.repositories import (
    AuditRepository,
    BookRepository,
    CurrencyRepository,
    DollarRateRepository,
    ExchangeRateTypeRepository,
    GenreRepository,
    PriceRepository,
    PublisherRepository,
    StockRepository,
    WebPriceRepository,
)
from book_manager.services.services import (
    AuditService,
    BookService,
    CurrencyService,
    DollarRateService,
    ExchangeRateTypeService,
    GenreService,
    PriceService,
    PublisherService,
    StockService,
    WebPriceService,
)
from book_manager.ui.console import (
    BookMenu,
    Console,
    CurrencyMenu,
    DollarRateMenu,
    ExchangeRateTypeMenu,
    GenreMenu,
    PriceMenu,
    PublisherMenu,
    StockMenu,
    WebMenu,
)


def _is_empty(connection: DatabaseConnection) -> bool:
    """Indica si la base de datos todavía no tiene datos cargados.

    Args:
        connection (DatabaseConnection): Conexión a la base de datos.

    Returns:
        bool: True si la tabla de géneros está vacía.
    """
    with connection.transaction() as session:
        return session.scalar(select(func.count(GenreModel.id))) == 0


def _load_default_data(
    connection: DatabaseConnection, data_dir: Path, sql_dir: Path
) -> None:
    """Carga los datos de precarga en la base ejecutando los archivos sql.

    Si faltan los archivos sql, primero se regeneran: se escriben los CSV
    de precarga y se migran a sql. Después se cargan siempre desde sql.

    Args:
        connection (DatabaseConnection): Conexión a la base de datos.
        data_dir (Path): Carpeta de los CSV de precarga.
        sql_dir (Path): Carpeta de los archivos sql.
    """
    try:
        load_from_sql(str(sql_dir), connection)
    except FileNotFoundError:
        print("No se encontraron los archivos sql; se regeneran.")
        load_initial_data(data_dir)
        migrate_data(str(data_dir), str(sql_dir), connection)
        load_from_sql(str(sql_dir), connection)


def build_services(connection: DatabaseConnection) -> dict[str, Any]:
    """Crea los repositorios y servicios de la aplicación, ya conectados.

    Es el único lugar donde se define el orden de construcción; lo usan
    tanto el menú como el proceso del scraper.

    Args:
        connection (DatabaseConnection): Conexión a la base de datos.

    Returns:
        dict[str, Any]: Los servicios por nombre: genre, publisher,
            currency, type, book, price, stock, rate, web_price y audit.
    """
    # Los repositorios se crean en orden: cada uno necesita los repositorios
    # de las entidades que referencia para reconstruir las relaciones.
    genre_repository = GenreRepository(connection)
    publisher_repository = PublisherRepository(connection)
    currency_repository = CurrencyRepository(connection)
    type_repository = ExchangeRateTypeRepository(connection)
    book_repository = BookRepository(
        connection, publisher_repository, genre_repository
    )
    price_repository = PriceRepository(
        connection, book_repository, currency_repository
    )
    stock_repository = StockRepository(connection, book_repository)
    web_price_repository = WebPriceRepository(connection, book_repository)
    rate_repository = DollarRateRepository(connection, type_repository)
    audit_repository = AuditRepository(connection)

    genre_service = GenreService(genre_repository, book_repository)
    publisher_service = PublisherService(
        publisher_repository, book_repository
    )
    currency_service = CurrencyService(currency_repository, price_repository)
    type_service = ExchangeRateTypeService(type_repository, rate_repository)
    book_service = BookService(
        book_repository,
        publisher_repository,
        genre_repository,
        price_repository,
        stock_repository,
        web_price_repository,
    )
    price_service = PriceService(
        price_repository, book_repository, currency_repository
    )
    stock_service = StockService(stock_repository, book_repository)
    rate_service = DollarRateService(rate_repository, type_repository)
    web_price_service = WebPriceService(
        web_price_repository,
        book_repository,
        price_repository,
        connection.url,
        rate_service,
    )
    audit_service = AuditService(audit_repository)

    # Cada operación de estos servicios queda registrada en la auditoría.
    for service in (
        genre_service,
        publisher_service,
        currency_service,
        type_service,
        book_service,
        price_service,
        stock_service,
        rate_service,
        web_price_service,
    ):
        service.set_auditor(audit_service)

    return {
        "genre": genre_service,
        "publisher": publisher_service,
        "currency": currency_service,
        "type": type_service,
        "book": book_service,
        "price": price_service,
        "stock": stock_service,
        "rate": rate_service,
        "web_price": web_price_service,
        "audit": audit_service,
    }


def main(
    import_default_data: bool = True,
    data_dir: Optional[Path] = None,
    database_url: str = "",
    sql_dir: Optional[Path] = None,
) -> None:
    """Inicializa la persistencia y ejecuta la interfaz de consola.

    Args:
        import_default_data (bool): Si es True y la base está vacía, la
            carga ejecutando los archivos sql de precarga. Nunca
            reemplaza datos que ya estén en la base.
        data_dir (Optional[Path]): Directorio de los CSV de precarga, que
            solo se usan para regenerar los sql si faltan. Por defecto
            usa migrations/csv dentro del paquete.
        database_url (str): URL de la base de datos. Si está vacía se usa
            el archivo SQLite por defecto.
        sql_dir (Optional[Path]): Directorio de los archivos sql. Por
            defecto usa migrations/sql dentro del paquete.
    """
    if data_dir is None:
        data_dir = Path(__file__).resolve().parent / "migrations" / "csv"
    data_dir = Path(data_dir)
    sql_dir = Path(sql_dir) if sql_dir else DEFAULT_SQL_DIR

    connection = DatabaseConnection(database_url)
    create_tables(connection.engine)
    if import_default_data and _is_empty(connection):
        _load_default_data(connection, data_dir, sql_dir)

    services = build_services(connection)
    genre_service = services["genre"]
    publisher_service = services["publisher"]
    currency_service = services["currency"]
    type_service = services["type"]
    book_service = services["book"]
    price_service = services["price"]
    stock_service = services["stock"]
    rate_service = services["rate"]

    console = Console(
        [
            GenreMenu(genre_service),
            PublisherMenu(publisher_service),
            CurrencyMenu(currency_service),
            ExchangeRateTypeMenu(type_service),
            BookMenu(book_service, publisher_service, genre_service),
            PriceMenu(
                price_service,
                book_service,
                currency_service,
                type_service,
                rate_service,
            ),
            StockMenu(stock_service, book_service),
            DollarRateMenu(rate_service, type_service),
            WebMenu(services["web_price"], services["audit"]),
        ]
    )
    console.run()
    connection.close()


if __name__ == "__main__":
    main()
