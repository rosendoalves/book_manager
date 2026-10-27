"""Punto de entrada de Book Manager."""

from pathlib import Path
from typing import Optional

from sqlalchemy import func, select

from book_manager.database.connection import DatabaseConnection
from book_manager.migrations.migrations import DEFAULT_SQL_DIR, migrate_data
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


def main(
    import_default_data: bool = True,
    data_dir: Optional[Path] = None,
    database_url: str = "",
) -> None:
    """Inicializa la persistencia y ejecuta la interfaz de consola.

    Args:
        import_default_data (bool): Si es True y la base está vacía, la
            carga con los datos de los CSV de precarga. Nunca reemplaza
            datos que ya estén en la base.
        data_dir (Optional[Path]): Directorio de los CSV de precarga. Por
            defecto usa migrations/csv dentro del paquete.
        database_url (str): URL de la base de datos. Si está vacía se usa
            el archivo SQLite por defecto.
    """
    if data_dir is None:
        data_dir = Path(__file__).resolve().parent / "migrations" / "csv"
    data_dir = Path(data_dir)

    connection = DatabaseConnection(database_url)
    create_tables(connection.engine)
    if import_default_data and _is_empty(connection):
        load_initial_data(data_dir)
        migrate_data(str(data_dir), str(DEFAULT_SQL_DIR), connection)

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
    ):
        service.set_auditor(audit_service)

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
        ]
    )
    console.run()
    connection.close()


if __name__ == "__main__":
    main()
