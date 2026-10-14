"""Migración de datos desde archivos CSV a la base de datos."""

import csv
import datetime
from pathlib import Path
from typing import Any, Optional

from sqlalchemy import Insert, Table, insert

from book_manager.database.connection import DatabaseConnection
from book_manager.models.models import Base

MIGRATIONS_DIR = Path(__file__).resolve().parent
DEFAULT_CSV_DIR = MIGRATIONS_DIR / "csv"
DEFAULT_SQL_DIR = MIGRATIONS_DIR / "sql"

# Tablas en orden de carga: primero las que no dependen de ninguna otra,
# para que las claves foráneas siempre apunten a filas ya insertadas.
TABLE_ORDER: tuple[str, ...] = (
    "genres",
    "publishers",
    "currencies",
    "exchange_rate_types",
    "books",
    "prices",
    "stocks",
    "dollar_rates",
)


def _convert_value(table: Table, column: str, value: str) -> Any:
    """Convierte un valor leído del CSV al tipo de su columna.

    Args:
        table (Table): Tabla a la que pertenece la columna.
        column (str): Nombre de la columna.
        value (str): Valor tal como aparece en el CSV.

    Returns:
        Any: El valor convertido (int, float, date o str).
    """
    python_type = table.columns[column].type.python_type
    if python_type is datetime.date:
        return datetime.date.fromisoformat(value)
    if python_type in (int, float):
        return python_type(value)
    return value


def _read_csv(csv_path: Path, table: Table) -> list[dict[str, Any]]:
    """Lee un archivo CSV y convierte cada fila a los tipos de la tabla.

    Args:
        csv_path (Path): Ruta del archivo CSV.
        table (Table): Tabla destino de los datos.

    Returns:
        list[dict[str, Any]]: Filas listas para insertar.
    """
    with open(csv_path, newline="", encoding="utf-8") as file:
        return [
            {
                column: _convert_value(table, column, value)
                for column, value in row.items()
            }
            for row in csv.DictReader(file)
        ]


def _to_sql(statement: Insert, connection: DatabaseConnection) -> str:
    """Genera el texto SQL de una sentencia con los valores incluidos.

    Args:
        statement (Insert): Sentencia INSERT de SQLAlchemy.
        connection (DatabaseConnection): Conexión, usada por su dialecto.

    Returns:
        str: Sentencia SQL terminada en punto y coma.
    """
    compiled = statement.compile(
        dialect=connection.engine.dialect,
        compile_kwargs={"literal_binds": True},
    )
    return f"{compiled};"


def migrate_data(
    csv_dir: str,
    sql_dir: str,
    connection: Optional[DatabaseConnection] = None,
) -> None:
    """Función encargada de la migración de datos de csv a sql.

    Se encarga de leer los archivos csv y crear los archivos sql para la
    inserción en la base de datos. Las tablas se crean de nuevo, así que
    la base queda con los mismos datos que los CSV.

    Args:
        csv_dir (str): Carpeta donde se encuentran los archivos csv de
            origen.
        sql_dir (str): Carpeta donde se deben guardar los archivos sql
            generados.
        connection (Optional[DatabaseConnection]): Conexión a usar. Si no
            se indica, se usa la base de datos por defecto.
    """
    csv_path = Path(csv_dir)
    sql_path = Path(sql_dir)
    sql_path.mkdir(parents=True, exist_ok=True)
    database = connection or DatabaseConnection()

    Base.metadata.drop_all(database.engine)
    Base.metadata.create_all(database.engine)

    with database.transaction() as session:
        for number, table_name in enumerate(TABLE_ORDER, start=1):
            table = Base.metadata.tables[table_name]
            rows = _read_csv(csv_path / f"{table_name}.csv", table)
            statements = [insert(table).values(**row) for row in rows]
            for statement in statements:
                session.execute(statement)
            sql_file = sql_path / f"{number:02d}_{table_name}.sql"
            sql_file.write_text(
                "\n".join(_to_sql(s, database) for s in statements) + "\n",
                encoding="utf-8",
            )
            print(f"{table_name}: {len(rows)} filas migradas -> "
                  f"{sql_file.name}")


if __name__ == "__main__":
    migrate_data(str(DEFAULT_CSV_DIR), str(DEFAULT_SQL_DIR))
