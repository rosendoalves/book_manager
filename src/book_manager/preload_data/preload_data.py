"""Datos de ejemplo y generación de archivos CSV para la carga inicial."""

import csv
from pathlib import Path
from typing import Any, Dict, List, Optional


_GENEROS = [
    {"id": 1, "nombre": "Literatura infantil y juvenil", "descripcion": "Categoria de Cuspide"},
    {"id": 2, "nombre": "Ficcion moderna y contemporanea", "descripcion": "Categoria de Cuspide"},
    {"id": 3, "nombre": "Policiales y de misterio", "descripcion": "Categoria de Cuspide"},
    {"id": 4, "nombre": "Psicologia", "descripcion": "Categoria de Cuspide"},
    {"id": 5, "nombre": "Meditacion y practicas complementarias", "descripcion": "Categoria de Cuspide"},
    {"id": 6, "nombre": "Ficcion contemporanea infantil", "descripcion": "Categoria de Cuspide"},
    {"id": 7, "nombre": "Literatura general", "descripcion": "Categoria de Cuspide"},
    {"id": 8, "nombre": "Artes", "descripcion": "Categoria de Cuspide"},
    {"id": 9, "nombre": "Ciencias y matematicas", "descripcion": "Categoria de Cuspide"},
    {"id": 10, "nombre": "Historia y arqueologia", "descripcion": "Categoria de Cuspide"},
]

_EDITORIALES = [
    {"id": 1, "nombre": "El Ateneo", "pais": "Argentina", "contacto": ""},
    {"id": 2, "nombre": "Plaza & Janes Editores", "pais": "No informado", "contacto": ""},
    {"id": 3, "nombre": "Suma de Letras", "pais": "No informado", "contacto": ""},
    {"id": 4, "nombre": "Planeta", "pais": "No informado", "contacto": ""},
    {"id": 5, "nombre": "Herder", "pais": "No informado", "contacto": ""},
    {"id": 6, "nombre": "Gaia Ediciones", "pais": "No informado", "contacto": ""},
    {"id": 7, "nombre": "Contraluz", "pais": "No informado", "contacto": ""},
    {"id": 8, "nombre": "Alfaguara", "pais": "No informado", "contacto": ""},
    {"id": 9, "nombre": "Catapulta", "pais": "Argentina", "contacto": ""},
    {"id": 10, "nombre": "Debolsillo", "pais": "No informado", "contacto": ""},
]

_MONEDAS = [
    {"id": 1, "codigo": "ARS", "nombre": "Peso argentino", "simbolo": "$"},
    {"id": 2, "codigo": "USD", "nombre": "Dolar estadounidense", "simbolo": "U$s"},
    {"id": 3, "codigo": "EUR", "nombre": "Euro", "simbolo": "EUR"},
    {"id": 4, "codigo": "BRL", "nombre": "Real brasileno", "simbolo": "R$"},
    {"id": 5, "codigo": "CLP", "nombre": "Peso chileno", "simbolo": "CLP$"},
    {"id": 6, "codigo": "UYU", "nombre": "Peso uruguayo", "simbolo": "UYU$"},
    {"id": 7, "codigo": "GBP", "nombre": "Libra esterlina", "simbolo": "GBP"},
    {"id": 8, "codigo": "JPY", "nombre": "Yen japones", "simbolo": "JPY"},
    {"id": 9, "codigo": "CAD", "nombre": "Dolar canadiense", "simbolo": "CAD$"},
    {"id": 10, "codigo": "CHF", "nombre": "Franco suizo", "simbolo": "CHF"},
]

_TIPOS_COTIZACION = [
    {
        "id": 1,
        "nombre": "Oficial (DolarAPI)",
        "descripcion": "https://dolarapi.com/v1/dolares/oficial; 2026-09-28 18:00 UTC",
    },
    {
        "id": 2,
        "nombre": "Blue (DolarAPI)",
        "descripcion": "https://dolarapi.com/v1/dolares/blue; 2026-09-28 20:58 UTC",
    },
    {
        "id": 3,
        "nombre": "Bolsa o MEP (DolarAPI)",
        "descripcion": "https://dolarapi.com/v1/dolares/bolsa; 2026-09-28 20:58 UTC",
    },
    {
        "id": 4,
        "nombre": "Contado con liquidacion (DolarAPI)",
        "descripcion": "https://dolarapi.com/v1/dolares/contadoconliqui; 2026-09-28 20:58 UTC",
    },
    {
        "id": 5,
        "nombre": "Mayorista (DolarAPI)",
        "descripcion": "https://dolarapi.com/v1/dolares/mayorista; 2026-09-28 16:17 UTC",
    },
    {
        "id": 6,
        "nombre": "Cripto (DolarAPI)",
        "descripcion": "https://dolarapi.com/v1/dolares/cripto; 2026-09-28 20:58 UTC",
    },
    {
        "id": 7,
        "nombre": "Tarjeta (DolarAPI)",
        "descripcion": "https://dolarapi.com/v1/dolares/tarjeta; 2026-09-28 18:00 UTC",
    },
    {
        "id": 8,
        "nombre": "Oficial billete (BNA)",
        "descripcion": "https://www.bna.com.ar/Personas; actualizacion visible 17:01 hora local",
    },
    {
        "id": 9,
        "nombre": "Oficial (Bluelytics)",
        "descripcion": "https://api.bluelytics.com.ar/v2/latest; 2026-09-28 19:45 UTC-3",
    },
    {
        "id": 10,
        "nombre": "Blue (Bluelytics)",
        "descripcion": "https://api.bluelytics.com.ar/v2/latest; 2026-09-28 19:45 UTC-3",
    },
]

_LIBROS_BASE = [
    ("La vaca y la espinaca", "LYNCH, AGUSTINA", 2019, "9789500210041", 1, 1),
    ("Ellas", "RIVERO, VIVIANA", 2026, "9789506448394", 2, 2),
    ("La asistenta", "MCFADDEN, FREIDA", 2024, "9789877392227", 3, 3),
    ("Verity", "HOOVER, COLLEEN", 2022, "9789504977629", 4, 3),
    ("Antes de que se enfrie el cafe", "KAWAGUCHI, TOSHIKAZU", 2022, "9789506446567", 2, 2),
    ("El hombre en busca de sentido", "FRANKL, VIKTOR E.", 2016, "9788425432026", 5, 4),
    ("Este dolor no es mio", "WOLYNN, MARK", 2018, "9788484456810", 6, 5),
    ("La hipotesis del amor", "HAZELWOOD, ALI", 2024, "9788418945182", 7, 6),
    ("Cadaver exquisito", "BAZTERRICA, AGUSTINA", 2023, "9789877386943", 8, 2),
    ("El principito mini (by Pablo Bernasconi)", "DE SAINT-EXUPERY, ANTOINE", 2025, "9789878153308", 9, 1),
    ("El extranjero", "CAMUS, ALBERT", 2021, "9789877254587", 10, 7),
]


_LIBROS = [
    {
        "id": numero,
        "isbn": isbn,
        "titulo": titulo,
        "autor": autor,
        "anio_publicacion": anio,
        "editorial_id": editorial_id,
        "genero_id": genero_id,
    }
    for numero, (titulo, autor, anio, isbn, editorial_id, genero_id) in enumerate(
        _LIBROS_BASE, start=1
    )
]

_PRECIOS_BASE = [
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

_PRECIOS = [
    {"id": numero, "libro_id": libro_id, "moneda_id": moneda_id, "monto": monto}
    for numero, (libro_id, moneda_id, monto) in enumerate(_PRECIOS_BASE, start=1)
]

_STOCKS = [
    {"libro_id": numero, "cantidad": 1 if numero < 11 else 0}
    for numero in range(1, 12)
]

_COTIZACIONES_DOLAR = [
    {"tipo_id": 1, "fecha": "2026-09-28", "compra": 1495, "venta": 1545},
    {"tipo_id": 2, "fecha": "2026-09-28", "compra": 1545, "venta": 1565},
    {"tipo_id": 3, "fecha": "2026-09-28", "compra": 1544, "venta": 1556.5},
    {"tipo_id": 4, "fecha": "2026-09-28", "compra": 1618.2, "venta": 1619.6},
    {"tipo_id": 5, "fecha": "2026-09-28", "compra": 1515.5, "venta": 1524.5},
    {"tipo_id": 6, "fecha": "2026-09-28", "compra": 1613.38, "venta": 1616.06},
    {"tipo_id": 7, "fecha": "2026-09-28", "compra": 1943.5, "venta": 2008.5},
    {"tipo_id": 8, "fecha": "2026-09-28", "compra": 1495, "venta": 1545},
    {"tipo_id": 9, "fecha": "2026-09-28", "compra": 1495, "venta": 1550},
    {"tipo_id": 10, "fecha": "2026-09-28", "compra": 1532, "venta": 1565},
]

_DATOS_INICIALES: Dict[str, List[Dict[str, Any]]] = {
    "generos.csv": _GENEROS,
    "editoriales.csv": _EDITORIALES,
    "monedas.csv": _MONEDAS,
    "tipos_cotizacion.csv": _TIPOS_COTIZACION,
    "libros.csv": _LIBROS,
    "precios.csv": _PRECIOS,
    "stocks.csv": _STOCKS,
    "cotizaciones_dolar.csv": _COTIZACIONES_DOLAR,
}


def cargar_datos_iniciales(
    ruta_destino: Optional[Path] = None, sobrescribir: bool = False
) -> List[Path]:
    """Crea los CSV de ejemplo y devuelve sus rutas.

    Por defecto escribe en ``migrations/csv`` y conserva cualquier archivo
    existente. Para regenerar los datos de ejemplo, se debe indicar
    ``sobrescribir=True``.
    """
    if ruta_destino is None:
        ruta_destino = Path(__file__).resolve().parent.parent / "migrations" / "csv"
    ruta_destino = Path(ruta_destino)
    ruta_destino.mkdir(parents=True, exist_ok=True)

    rutas_creadas = []
    for nombre_archivo, registros in _DATOS_INICIALES.items():
        ruta_archivo = ruta_destino / nombre_archivo
        rutas_creadas.append(ruta_archivo)
        if ruta_archivo.exists() and not sobrescribir:
            continue

        with ruta_archivo.open("w", encoding="utf-8", newline="") as archivo:
            escritor = csv.DictWriter(
                archivo,
                fieldnames=list(registros[0]),
                lineterminator="\n",
            )
            escritor.writeheader()
            escritor.writerows(registros)

    return rutas_creadas
