"""Spider que obtiene los datos de los libros del sitio de Cúspide."""

import json
import re
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import Any, Optional
from urllib.parse import quote_plus

import scrapy
from scrapy.http import Request, Response

from book_manager.entities.entities import Book
from book_manager.scraper.items import BookItem
from book_manager.scraper.loaders import BookLoader
from book_manager.services.services import WebPriceService


class CuspideSpider(scrapy.Spider):
    """Busca en Cúspide cada título del catálogo y extrae sus datos.

    Solo se trabaja con los libros propios: se busca por título y se
    siguen los primeros resultados de cada búsqueda. Los pipelines
    descartan lo que no pertenezca al catálogo.
    """

    name = "cuspide"
    allowed_domains = ["cuspide.com"]
    search_url = "https://cuspide.com/?s={query}&post_type=product"
    max_results = 10

    def __init__(
        self,
        books: list[Book],
        web_price_service: WebPriceService,
        threshold: float,
        alerts_path: Path,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        """Recibe los libros a buscar, el servicio y los datos de alertas.

        Args:
            books (list[Book]): Libros del catálogo propio.
            web_price_service (WebPriceService): Servicio de precios web.
            threshold (float): Porcentaje de diferencia que genera alerta.
            alerts_path (Path): Archivo CSV donde se escriben las alertas.
        """
        super().__init__(*args, **kwargs)
        self.catalog: dict[str, Book] = {book.isbn: book for book in books}
        self.web_price_service: WebPriceService = web_price_service
        self.threshold: float = threshold
        self.alerts_path: Path = alerts_path

    async def start(self) -> AsyncIterator[Request]:
        """Genera una búsqueda por cada título del catálogo."""
        for book in self.catalog.values():
            # Cúspide no encuentra títulos con paréntesis, se buscan sin ellos.
            title = re.sub(r"\(.*?\)", "", book.title).strip()
            url = self.search_url.format(query=quote_plus(title))
            yield scrapy.Request(url, callback=self.parse)

    def parse(self, response: Response) -> Iterator[Request]:
        """Sigue los primeros resultados de una búsqueda.

        Args:
            response (Response): Página de resultados de la búsqueda.

        Yields:
            Request: Pedido de la página de cada producto.
        """
        cards = response.css("div.product-small.col")[: self.max_results]
        for card in cards:
            link = card.css("p.product-title a::attr(href)").get()
            if link:
                yield response.follow(link, callback=self.parse_product)

    def parse_product(self, response: Response) -> BookItem:
        """Extrae los datos de la página de un producto.

        Args:
            response (Response): Página del producto.

        Returns:
            BookItem: Item con los campos ya limpiados por el loader.
        """
        loader = BookLoader(item=BookItem(), response=response)
        loader.add_css("isbn", "span.sku::text")
        loader.add_css("title", "h1.product-title::text")
        # Con oferta el precio vigente va en <ins>; si no, hay un solo bdi.
        loader.add_css("price", "p.product-page-price ins bdi ::text")
        loader.add_css("price", "p.product-page-price bdi ::text")
        # Sin stock la página no muestra el precio, pero sí sus datos JSON-LD.
        loader.add_value("price", self.__json_ld_price(response))
        loader.add_xpath(
            "price_usd", '//span[contains(text(), "U$s")]/span/text()'
        )
        loader.add_css(
            "image_url",
            ".woocommerce-product-gallery__image a::attr(href)",
        )
        loader.add_css("payment_methods", "#contentPaymentsPopUpArg li::text")
        self.__add_description(loader, response)
        loader.add_value("url", response.url)
        return loader.load_item()

    @staticmethod
    def __json_ld_price(response: Response) -> Optional[float]:
        """Busca el precio del producto en los datos JSON-LD de la página.

        Args:
            response (Response): Página del producto.

        Returns:
            Optional[float]: El precio en pesos, o None si no figura.
        """
        for script in response.xpath(
            '//script[@type="application/ld+json"]/text()'
        ).getall():
            try:
                data = json.loads(script)
            except ValueError:
                continue
            for node in data.get("@graph", [data]):
                if node.get("@type") == "Product" and node.get("offers"):
                    return float(node["offers"][0]["price"])
        return None

    @staticmethod
    def __add_description(loader: BookLoader, response: Response) -> None:
        """Agrega la descripción detallada al loader.

        Une los párrafos del panel "Descripción" (sin los ocultos que solo
        repiten ISBN y autor) con las filas de "Especificaciones".

        Args:
            loader (BookLoader): Loader del producto.
            response (Response): Página del producto.
        """
        section = (
            '//h5[normalize-space()="{}"]/ancestor::div[@class="row"][1]'
        )
        paragraphs = response.xpath(
            section.format("Descripción")
            + '//div[contains(@class, "panel")]'
            + '/p[not(contains(@class, "livriz-hidden"))]'
        )
        for paragraph in paragraphs:
            loader.add_value(
                "description", " ".join(paragraph.xpath(".//text()").getall())
            )
        rows = response.xpath(
            section.format("Especificaciones") + "//table//tr"
        )
        for row in rows:
            label = " ".join(row.xpath("./th//text()").getall()).strip()
            value = " ".join(row.xpath("./td//text()").getall()).strip()
            if label and value:
                loader.add_value("description", f"{label}: {value}")
