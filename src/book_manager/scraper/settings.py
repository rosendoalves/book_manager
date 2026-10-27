"""Configuración de Scrapy para el scraper de Cúspide."""

BOT_NAME = "book_manager"

# Se respeta el robots.txt del sitio y se hacen pocos pedidos por vez.
ROBOTSTXT_OBEY = True
DOWNLOAD_DELAY = 1
CONCURRENT_REQUESTS_PER_DOMAIN = 2

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

# Primero se filtra lo que no es del catálogo, después se guarda y al
# final se generan las alertas con lo guardado.
ITEM_PIPELINES = {
    "book_manager.scraper.pipelines.CatalogFilterPipeline": 100,
    "book_manager.scraper.pipelines.WebPricePipeline": 200,
    "book_manager.scraper.pipelines.PriceAlertPipeline": 300,
}

LOG_LEVEL = "WARNING"
FEED_EXPORT_ENCODING = "utf-8"
