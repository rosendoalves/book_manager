"""Pipelines para procesar los items obtenidos."""

import datetime
from typing import Any

from scrapy.crawler import Crawler
from scrapy.exceptions import DropItem

from book_manager.entities.entities import WebPrice
from book_manager.scraper.items import BookItem


class CatalogFilterPipeline:
    """Descarta los items que no sirven para el catálogo propio."""

    def __init__(self, crawler: Crawler) -> None:
        """Guarda el crawler y prepara el registro de ISBN ya vistos.

        Args:
            crawler (Crawler): Crawler que ejecuta el spider.
        """
        self.crawler: Crawler = crawler
        self.seen: set[str] = set()

    @classmethod
    def from_crawler(cls, crawler: Crawler) -> "CatalogFilterPipeline":
        """Crea el pipeline con el crawler de la corrida."""
        return cls(crawler)

    def process_item(self, item: BookItem) -> BookItem:
        """Deja pasar solo libros del catálogo, con precio y sin repetir.

        Args:
            item (BookItem): Item ya limpiado por el loader.

        Returns:
            BookItem: El mismo item si cumple las condiciones.

        Raises:
            DropItem: Si no es del catálogo, no tiene precio o ya se vio.
        """
        spider: Any = self.crawler.spider
        isbn = item.get("isbn")
        if isbn not in spider.catalog:
            raise DropItem(
                f"El ISBN {isbn} no está en el catálogo.", log_level="DEBUG"
            )
        if item.get("price") is None:
            raise DropItem(f"El libro con ISBN {isbn} no tiene precio.")
        if isbn in self.seen:
            raise DropItem(
                f"El ISBN {isbn} ya fue procesado.", log_level="DEBUG"
            )
        self.seen.add(isbn)
        return item


class WebPricePipeline:
    """Guarda cada item como un WebPrice a través del servicio."""

    def __init__(self, crawler: Crawler) -> None:
        """Guarda el crawler de la corrida.

        Args:
            crawler (Crawler): Crawler que ejecuta el spider.
        """
        self.crawler: Crawler = crawler

    @classmethod
    def from_crawler(cls, crawler: Crawler) -> "WebPricePipeline":
        """Crea el pipeline con el crawler de la corrida."""
        return cls(crawler)

    def process_item(self, item: BookItem) -> BookItem:
        """Convierte el item en un WebPrice y lo registra.

        Args:
            item (BookItem): Item que pasó el filtro del catálogo.

        Returns:
            BookItem: El mismo item, ya guardado.

        Raises:
            DropItem: Si los datos no cumplen las reglas de la entidad.
        """
        spider: Any = self.crawler.spider
        service = spider.web_price_service
        try:
            web_price = service.create(
                WebPrice(
                    service.next_id(),
                    spider.catalog[item["isbn"]],
                    item["price"],
                    item.get("price_usd", 0),
                    item.get("image_url", ""),
                    item.get("payment_methods", ""),
                    item.get("description", ""),
                    item["url"],
                    datetime.datetime.now(),
                )
            )
        except (TypeError, ValueError) as error:
            raise DropItem(
                f"No se pudo guardar el ISBN {item['isbn']}: {error}"
            ) from error
        item["web_price_id"] = web_price.id
        return item


class PriceAlertPipeline:
    """Genera el CSV de alertas con los precios guardados en la corrida.

    Cada item llega con el ID del WebPrice que guardó WebPricePipeline;
    al cerrar el spider se leen esos registros del servicio y se comparan
    con los precios internos.
    """

    def __init__(self, crawler: Crawler) -> None:
        """Guarda el crawler y prepara la lista de IDs de la corrida.

        Args:
            crawler (Crawler): Crawler que ejecuta el spider.
        """
        self.crawler: Crawler = crawler
        self.saved_ids: list[int] = []

    @classmethod
    def from_crawler(cls, crawler: Crawler) -> "PriceAlertPipeline":
        """Crea el pipeline con el crawler de la corrida."""
        return cls(crawler)

    def process_item(self, item: BookItem) -> BookItem:
        """Registra el ID del precio web guardado para este item.

        Args:
            item (BookItem): Item ya guardado por WebPricePipeline.

        Returns:
            BookItem: El mismo item, sin cambios.
        """
        self.saved_ids.append(item["web_price_id"])
        return item

    def close_spider(self) -> None:
        """Escribe el archivo de alertas al terminar el rastreo."""
        spider: Any = self.crawler.spider
        service = spider.web_price_service
        web_prices = [
            service.read_by_id(web_price_id)
            for web_price_id in self.saved_ids
        ]
        count = service.export_alerts(
            spider.alerts_path, web_prices, spider.threshold
        )
        print(
            f"Alertas de precio: {count}. "
            f"Archivo generado en {spider.alerts_path}"
        )
