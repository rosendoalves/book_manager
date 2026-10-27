"""Items que representan los datos obtenidos de cada libro de la web."""

import scrapy


class BookItem(scrapy.Item):
    """Datos de un libro tal como se publican en el sitio de Cúspide."""

    isbn = scrapy.Field()
    title = scrapy.Field()
    price = scrapy.Field()
    price_usd = scrapy.Field()
    image_url = scrapy.Field()
    payment_methods = scrapy.Field()
    description = scrapy.Field()
    url = scrapy.Field()
    # Lo completa WebPricePipeline con el ID del WebPrice guardado.
    web_price_id = scrapy.Field()
