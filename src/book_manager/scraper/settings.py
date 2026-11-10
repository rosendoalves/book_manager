"""Configuración de Scrapy para el scraper de Cúspide."""

BOT_NAME = "book_manager"

# Dónde busca Scrapy los spiders (necesario para "scrapy crawl cuspide").
SPIDER_MODULES = ["book_manager.scraper.spiders"]
NEWSPIDER_MODULE = "book_manager.scraper.spiders"

# Se respeta el robots.txt del sitio y se hacen pocos pedidos por vez.
ROBOTSTXT_OBEY = True
DOWNLOAD_DELAY = 1
CONCURRENT_REQUESTS_PER_DOMAIN = 2

# El bot se identifica con el nombre del proyecto, sin hacerse pasar por un
# navegador.
USER_AGENT = "book_manager (+https://github.com/rosendoalves/book_manager)"

# Primero se filtra lo que no es del catálogo, después se guarda y al
# final se generan las alertas con lo guardado.
ITEM_PIPELINES = {
    "book_manager.scraper.pipelines.CatalogFilterPipeline": 100,
    "book_manager.scraper.pipelines.WebPricePipeline": 200,
    "book_manager.scraper.pipelines.PriceAlertPipeline": 300,
}

LOG_LEVEL = "WARNING"
FEED_EXPORT_ENCODING = "utf-8"
