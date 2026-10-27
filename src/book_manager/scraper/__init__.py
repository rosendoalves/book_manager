"""Scraper de Cúspide: items, loaders, pipelines y spider."""

import datetime
from pathlib import Path
from typing import Optional

from scrapy.crawler import CrawlerProcess
from scrapy.settings import Settings

from book_manager.entities.entities import Book
from book_manager.scraper.spiders.cuspide import CuspideSpider
from book_manager.services.services import WebPriceService

SETTINGS_MODULE = "book_manager.scraper.settings"
DEFAULT_ALERTS_DIR = Path(__file__).resolve().parent.parent / "exports"


def run_spider(
    books: list[Book],
    web_price_service: WebPriceService,
    threshold: float,
    alerts_dir: Optional[Path] = None,
) -> Path:
    """Ejecuta el spider de Cúspide y genera el archivo de alertas.

    Bloquea hasta que termina el rastreo. Los datos se guardan a través
    del servicio recibido, así sus repositorios quedan actualizados. Al
    finalizar se escribe un CSV con los libros cuyo precio web difiere del
    interno en más del porcentaje indicado.

    Nota: el reactor de Twisted solo puede iniciarse una vez por proceso,
    por lo que esta función no puede llamarse dos veces en la misma
    ejecución. Por eso el menú la lanza en un proceso nuevo cada vez
    (ver scraper/__main__.py).

    Args:
        books (list[Book]): Libros del catálogo que se buscan en la web.
        web_price_service (WebPriceService): Servicio donde se guardan los
            datos extraídos.
        threshold (float): Porcentaje de diferencia que genera una alerta.
        alerts_dir (Optional[Path]): Carpeta donde se deja el CSV de
            alertas. Por defecto, la carpeta exports.

    Returns:
        Path: Ruta del archivo de alertas generado.

    Raises:
        ValueError: Si el porcentaje no es válido (antes de rastrear).
    """
    web_price_service.validate_threshold(threshold)
    folder = Path(alerts_dir) if alerts_dir else DEFAULT_ALERTS_DIR
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    alerts_path = folder / f"price_alerts_{stamp}.csv"
    settings = Settings()
    settings.setmodule(SETTINGS_MODULE)
    process = CrawlerProcess(settings)
    process.crawl(
        CuspideSpider,
        books=books,
        web_price_service=web_price_service,
        threshold=threshold,
        alerts_path=alerts_path,
    )
    process.start()
    return alerts_path
