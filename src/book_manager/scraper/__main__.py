"""Ejecuta el scraper desde la línea de comandos.

Uso: python -m book_manager.scraper <porcentaje> [url_base_de_datos]
"""

import sys
from typing import Optional

from book_manager.database.connection import DatabaseConnection
from book_manager.main import build_services
from book_manager.scraper import run_spider
from book_manager.services.services import WebPriceService

USAGE = "Uso: python -m book_manager.scraper <porcentaje> [url_base_de_datos]"


def parse_arguments(arguments: list[str]) -> tuple[float, str]:
    """Interpreta los argumentos de la línea de comandos.

    Args:
        arguments (list[str]): Argumentos, sin el nombre del programa.

    Returns:
        tuple[float, str]: Porcentaje de diferencia y URL de la base (vacía
            si no se indicó).

    Raises:
        ValueError: Si faltan argumentos o el porcentaje no es válido.
    """
    if not 1 <= len(arguments) <= 2:
        raise ValueError(USAGE)
    try:
        threshold = float(arguments[0].replace(",", "."))
    except ValueError:
        raise ValueError(f"El porcentaje '{arguments[0]}' no es un número.")
    WebPriceService.validate_threshold(threshold)
    return threshold, arguments[1] if len(arguments) == 2 else ""


def main(arguments: Optional[list[str]] = None) -> int:
    """Rastrea Cúspide y muestra la ruta del archivo de alertas.

    Args:
        arguments (Optional[list[str]]): Argumentos; por defecto, los de
            sys.argv.

    Returns:
        int: Código de salida: 0 si terminó bien, 2 si los argumentos no
            son válidos.
    """
    if arguments is None:
        arguments = sys.argv[1:]
    try:
        threshold, database_url = parse_arguments(arguments)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    connection = DatabaseConnection(database_url)
    try:
        services = build_services(connection)
        alerts_path = run_spider(
            services["book"].read_all(), services["web_price"], threshold
        )
    finally:
        connection.close()
    print(f"{WebPriceService.ALERTS_MARKER}{alerts_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
