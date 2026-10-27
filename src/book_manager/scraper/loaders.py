"""Loaders que limpian y convierten los datos extraídos de la web."""

import re
from typing import Optional

from itemloaders.processors import Join, MapCompose, TakeFirst
from scrapy.loader import ItemLoader


def clean_text(value: str) -> Optional[str]:
    """Quita espacios sobrantes y compacta los saltos de línea internos.

    Args:
        value (str): Texto tal como viene del HTML.

    Returns:
        Optional[str]: El texto limpio, o None si queda vacío (así el
            loader lo descarta).
    """
    text = " ".join(str(value).split())
    return text or None


def clean_payment(value: str) -> Optional[str]:
    """Limpia una forma de pago y le quita el "> " inicial de la lista.

    Args:
        value (str): Texto del elemento de la lista de pagos.

    Returns:
        Optional[str]: La forma de pago limpia, o None si queda vacía.
    """
    text = clean_text(value)
    if text is None:
        return None
    return clean_text(text.lstrip(">"))


def parse_price(value: str) -> Optional[float]:
    """Convierte un precio con formato argentino en un número.

    El punto separa los miles y la coma los decimales: "$ 48.999,00"
    devuelve 48999.0 y "31,41" devuelve 31.41. Si ya es un número se
    devuelve como float.

    Args:
        value (str): Texto del precio, con o sin símbolo de moneda.

    Returns:
        Optional[float]: El precio, o None si el texto no tiene un número.
    """
    if isinstance(value, (int, float)):
        return float(value)
    digits = re.sub(r"[^\d,]", "", str(value).replace(".", ""))
    if not digits or digits == ",":
        return None
    return float(digits.replace(",", "."))


class BookLoader(ItemLoader):
    """Loader de BookItem: limpia cada campo y se queda con un valor."""

    default_input_processor = MapCompose(clean_text)
    default_output_processor = TakeFirst()

    price_in = MapCompose(parse_price)
    price_usd_in = MapCompose(parse_price)
    payment_methods_in = MapCompose(clean_payment)
    payment_methods_out = Join("; ")
    description_out = Join("\n")
