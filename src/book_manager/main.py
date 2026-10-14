"""Punto de entrada de Book Manager."""

from pathlib import Path
from typing import Optional

from book_manager.preload_data.preload_data import load_initial_data
from book_manager.repositories.repositories import (
    BookRepository,
    CurrencyRepository,
    DollarRateRepository,
    ExchangeRateTypeRepository,
    GenreRepository,
    PriceRepository,
    PublisherRepository,
    StockRepository,
)
from book_manager.services.services import (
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


def main(
    import_default_data: bool = True, data_dir: Optional[Path] = None
) -> None:
    """Inicializa la persistencia y ejecuta la interfaz de consola.

    Args:
        import_default_data (bool): Si es True, crea los CSV de precarga que
            falten. Nunca reemplaza los CSV existentes.
        data_dir (Optional[Path]): Directorio de los CSV. Por defecto usa
            migrations/csv dentro del paquete.
    """
    if data_dir is None:
        data_dir = Path(__file__).resolve().parent / "migrations" / "csv"
    data_dir = Path(data_dir)

    if import_default_data:
        load_initial_data(data_dir)

    # Los repositorios se crean en orden: cada uno necesita los repositorios
    # de las entidades que referencia para reconstruir las relaciones.
    genre_repository = GenreRepository(data_dir / "genres.csv")
    publisher_repository = PublisherRepository(data_dir / "publishers.csv")
    currency_repository = CurrencyRepository(data_dir / "currencies.csv")
    type_repository = ExchangeRateTypeRepository(
        data_dir / "exchange_rate_types.csv"
    )
    book_repository = BookRepository(
        data_dir / "books.csv", publisher_repository, genre_repository
    )
    price_repository = PriceRepository(
        data_dir / "prices.csv", book_repository, currency_repository
    )
    stock_repository = StockRepository(
        data_dir / "stocks.csv", book_repository
    )
    rate_repository = DollarRateRepository(
        data_dir / "dollar_rates.csv", type_repository
    )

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
    )
    price_service = PriceService(
        price_repository, book_repository, currency_repository
    )
    stock_service = StockService(stock_repository, book_repository)
    rate_service = DollarRateService(rate_repository, type_repository)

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


if __name__ == "__main__":
    main()
