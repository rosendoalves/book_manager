"""Scraper de Cúspide: items, loaders, pipelines y spider."""

from scrapy.crawler import CrawlerProcess
from scrapy.settings import Settings

from book_manager.entities.entities import Book
from book_manager.scraper.spiders.cuspide import CuspideSpider
from book_manager.services.services import WebPriceService

SETTINGS_MODULE = "book_manager.scraper.settings"


def run_spider(books: list[Book], web_price_service: WebPriceService) -> None:
    """Ejecuta el spider de Cúspide para los libros del catálogo.

    Bloquea hasta que termina el rastreo. Los datos se guardan a través
    del servicio recibido, así sus repositorios quedan actualizados.

    Nota: el reactor de Twisted solo puede iniciarse una vez por proceso,
    por lo que esta función no puede llamarse dos veces en la misma
    ejecución. Eso se resuelve al integrarla en el menú (Ejercicio 07).

    Args:
        books (list[Book]): Libros del catálogo que se buscan en la web.
        web_price_service (WebPriceService): Servicio donde se guardan los
            datos extraídos.
    """
    settings = Settings()
    settings.setmodule(SETTINGS_MODULE)
    process = CrawlerProcess(settings)
    process.crawl(
        CuspideSpider, books=books, web_price_service=web_price_service
    )
    process.start()
