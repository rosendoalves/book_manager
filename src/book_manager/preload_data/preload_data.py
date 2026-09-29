"""Datos de ejemplo y generación de archivos CSV para la carga inicial.

Los libros, editoriales, categorías y precios se tomaron de Cúspide el
2026-09-28; las cotizaciones, de DolarAPI, BNA y Bluelytics el mismo día.
"""

import csv
from pathlib import Path
from typing import Any, Optional

_SOURCE_CATEGORY = "Cuspide category"
_NOT_REPORTED = "Not reported"

_GENRE_NAMES = [
    "Literatura infantil y juvenil",
    "Ficcion moderna y contemporanea",
    "Policiales y de misterio",
    "Psicologia",
    "Meditacion y practicas complementarias",
    "Ficcion contemporanea infantil",
    "Literatura general",
    "Artes",
    "Ciencias y matematicas",
    "Historia y arqueologia",
]

_GENRES = [
    {"id": number, "name": name, "description": _SOURCE_CATEGORY}
    for number, name in enumerate(_GENRE_NAMES, start=1)
]

# (nombre, país)
_PUBLISHER_DATA = [
    ("El Ateneo", "Argentina"),
    ("Plaza & Janes Editores", _NOT_REPORTED),
    ("Suma de Letras", _NOT_REPORTED),
    ("Planeta", _NOT_REPORTED),
    ("Herder", _NOT_REPORTED),
    ("Gaia Ediciones", _NOT_REPORTED),
    ("Contraluz", _NOT_REPORTED),
    ("Alfaguara", _NOT_REPORTED),
    ("Catapulta", "Argentina"),
    ("Debolsillo", _NOT_REPORTED),
]

_PUBLISHERS = [
    {"id": number, "name": name, "country": country, "contact": ""}
    for number, (name, country) in enumerate(_PUBLISHER_DATA, start=1)
]

# (código, nombre, símbolo)
_CURRENCY_DATA = [
    ("ARS", "Argentine peso", "$"),
    ("USD", "US dollar", "U$s"),
    ("EUR", "Euro", "EUR"),
    ("BRL", "Brazilian real", "R$"),
    ("CLP", "Chilean peso", "CLP$"),
    ("UYU", "Uruguayan peso", "UYU$"),
    ("GBP", "Pound sterling", "GBP"),
    ("JPY", "Japanese yen", "JPY"),
    ("CAD", "Canadian dollar", "CAD$"),
    ("CHF", "Swiss franc", "CHF"),
]

_CURRENCIES = [
    {"id": number, "code": code, "name": name, "symbol": symbol}
    for number, (code, name, symbol) in enumerate(_CURRENCY_DATA, start=1)
]

_DOLARAPI = "https://dolarapi.com/v1/dolares"
_BLUELYTICS = "https://api.bluelytics.com.ar/v2/latest"

# (nombre, fuente y hora de captura)
_RATE_TYPE_DATA = [
    ("Oficial (DolarAPI)", f"{_DOLARAPI}/oficial; 2026-09-28 18:00 UTC"),
    ("Blue (DolarAPI)", f"{_DOLARAPI}/blue; 2026-09-28 20:58 UTC"),
    ("Bolsa o MEP (DolarAPI)", f"{_DOLARAPI}/bolsa; 2026-09-28 20:58 UTC"),
    (
        "Contado con liquidacion (DolarAPI)",
        f"{_DOLARAPI}/contadoconliqui; 2026-09-28 20:58 UTC",
    ),
    (
        "Mayorista (DolarAPI)",
        f"{_DOLARAPI}/mayorista; 2026-09-28 16:17 UTC",
    ),
    ("Cripto (DolarAPI)", f"{_DOLARAPI}/cripto; 2026-09-28 20:58 UTC"),
    ("Tarjeta (DolarAPI)", f"{_DOLARAPI}/tarjeta; 2026-09-28 18:00 UTC"),
    (
        "Oficial billete (BNA)",
        "https://www.bna.com.ar/Personas; visible update 17:01 local time",
    ),
    ("Oficial (Bluelytics)", f"{_BLUELYTICS}; 2026-09-28 19:45 UTC-3"),
    ("Blue (Bluelytics)", f"{_BLUELYTICS}; 2026-09-28 19:45 UTC-3"),
]

_EXCHANGE_RATE_TYPES = [
    {"id": number, "name": name, "description": description}
    for number, (name, description) in enumerate(_RATE_TYPE_DATA, start=1)
]

# (título, autor, año, ISBN, editorial_id, género_id)
_BOOK_DATA = [
    ("La vaca y la espinaca", "LYNCH, AGUSTINA", 2019, "9789500210041", 1, 1),
    ("Ellas", "RIVERO, VIVIANA", 2026, "9789506448394", 2, 2),
    ("La asistenta", "MCFADDEN, FREIDA", 2024, "9789877392227", 3, 3),
    ("Verity", "HOOVER, COLLEEN", 2022, "9789504977629", 4, 3),
    (
        "Antes de que se enfrie el cafe",
        "KAWAGUCHI, TOSHIKAZU",
        2022,
        "9789506446567",
        2,
        2,
    ),
    (
        "El hombre en busca de sentido",
        "FRANKL, VIKTOR E.",
        2016,
        "9788425432026",
        5,
        4,
    ),
    ("Este dolor no es mio", "WOLYNN, MARK", 2018, "9788484456810", 6, 5),
    ("La hipotesis del amor", "HAZELWOOD, ALI", 2024, "9788418945182", 7, 6),
    (
        "Cadaver exquisito",
        "BAZTERRICA, AGUSTINA",
        2023,
        "9789877386943",
        8,
        2,
    ),
    (
        "El principito mini (by Pablo Bernasconi)",
        "DE SAINT-EXUPERY, ANTOINE",
        2025,
        "9789878153308",
        9,
        1,
    ),
    ("El extranjero", "CAMUS, ALBERT", 2021, "9789877254587", 10, 7),
]

_BOOKS = [
    {
        "id": number,
        "isbn": isbn,
        "title": title,
        "author": author,
        "publication_year": year,
        "publisher_id": publisher_id,
        "genre_id": genre_id,
    }
    for number, (title, author, year, isbn, publisher_id, genre_id)
    in enumerate(_BOOK_DATA, start=1)
]

# (libro_id, moneda_id, importe): moneda 1 = ARS, moneda 2 = USD
_PRICE_DATA = [
    (1, 1, 30900), (1, 2, 20.00),
    (2, 1, 44999), (2, 2, 29.13),
    (3, 1, 45999), (3, 2, 29.77),
    (4, 1, 50900), (4, 2, 32.94),
    (5, 1, 41999), (5, 2, 27.18),
    (6, 1, 22900), (6, 2, 14.82),
    (7, 1, 47500), (7, 2, 30.74),
    (8, 1, 58500), (8, 2, 37.86),
    (9, 1, 46699), (9, 2, 30.23),
    (10, 1, 11900), (10, 2, 7.70),
    (11, 1, 29900),
]

_PRICES = [
    {
        "id": number,
        "book_id": book_id,
        "currency_id": currency_id,
        "amount": amount,
    }
    for number, (book_id, currency_id, amount)
    in enumerate(_PRICE_DATA, start=1)
]

# El stock 1/0 representa la disponibilidad visible en Cúspide.
_STOCKS = [
    {"book_id": number, "quantity": 1 if number < 11 else 0}
    for number in range(1, 12)
]

# (tipo_id, compra, venta), todas del 2026-09-28
_RATE_DATA = [
    (1, 1495, 1545),
    (2, 1545, 1565),
    (3, 1544, 1556.5),
    (4, 1618.2, 1619.6),
    (5, 1515.5, 1524.5),
    (6, 1613.38, 1616.06),
    (7, 1943.5, 2008.5),
    (8, 1495, 1545),
    (9, 1495, 1550),
    (10, 1532, 1565),
]

_DOLLAR_RATES = [
    {"rate_type_id": type_id, "date": "2026-09-28", "buy": buy, "sell": sell}
    for type_id, buy, sell in _RATE_DATA
]

_INITIAL_DATA: dict[str, list[dict[str, Any]]] = {
    "genres.csv": _GENRES,
    "publishers.csv": _PUBLISHERS,
    "currencies.csv": _CURRENCIES,
    "exchange_rate_types.csv": _EXCHANGE_RATE_TYPES,
    "books.csv": _BOOKS,
    "prices.csv": _PRICES,
    "stocks.csv": _STOCKS,
    "dollar_rates.csv": _DOLLAR_RATES,
}


def load_initial_data(
    target_dir: Optional[Path] = None, overwrite: bool = False
) -> list[Path]:
    """Crea los CSV de ejemplo y devuelve sus rutas.

    Por defecto escribe en migrations/csv y conserva cualquier archivo
    existente. Para regenerar los datos de ejemplo se debe indicar
    overwrite=True.

    Args:
        target_dir (Optional[Path]): Directorio destino de los CSV.
        overwrite (bool): Si es True, reemplaza los archivos existentes.

    Returns:
        list[Path]: Rutas de los ocho archivos CSV.
    """
    if target_dir is None:
        target_dir = Path(__file__).resolve().parent.parent / "migrations"
        target_dir = target_dir / "csv"
    target_dir = Path(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    paths = []
    for file_name, records in _INITIAL_DATA.items():
        path = target_dir / file_name
        paths.append(path)
        if path.exists() and not overwrite:
            continue

        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(
                file, fieldnames=list(records[0]), lineterminator="\n"
            )
            writer.writeheader()
            writer.writerows(records)

    return paths
