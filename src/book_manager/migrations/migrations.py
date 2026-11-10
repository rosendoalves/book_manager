"""Migración de datos desde archivos CSV a la base de datos."""

import csv
import datetime
from pathlib import Path
from typing import Any, Optional

from sqlalchemy import Insert, Table, insert, text

from book_manager.database.connection import DatabaseConnection
from book_manager.models.models import Base

MIGRATIONS_DIR = Path(__file__).resolve().parent
DEFAULT_CSV_DIR = MIGRATIONS_DIR / "csv"
DEFAULT_SQL_DIR = MIGRATIONS_DIR / "sql"

# Orden de carga: primero las tablas que no dependen de otras.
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
    """Convierte un valor del CSV al tipo de su columna.

    Args:
        table (Table): Tabla de la columna.
        column (str): Nombre de la columna.
        value (str): Valor leído del CSV.

    Returns:
        Any: El valor como int, float, date o str.
    """
    python_type = table.columns[column].type.python_type
    if python_type is datetime.date:
        return datetime.date.fromisoformat(value)
    if python_type in (int, float):
        return python_type(value)
    return value


def _read_csv(csv_path: Path, table: Table) -> list[dict[str, Any]]:
    """Lee un CSV y convierte sus filas a los tipos de la tabla.

    Args:
        csv_path (Path): Ruta del CSV.
        table (Table): Tabla destino.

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
    """Devuelve el INSERT como texto SQL, con los valores incluidos.

    Args:
        statement (Insert): Sentencia de SQLAlchemy.
        connection (DatabaseConnection): Conexión, por su dialecto SQL.

    Returns:
        str: La sentencia terminada en punto y coma.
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
    inserción en la base de datos. Recrea las tablas antes de cargarlas.

    Args:
        csv_dir (str): Carpeta donde se encuentran los archivos csv de
            origen.
        sql_dir (str): Carpeta donde se deben guardar los archivos sql
            generados.
        connection (Optional[DatabaseConnection]): Conexión a usar; por
            defecto, la de DatabaseConnection().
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


def load_from_sql(
    sql_dir: str,
    connection: Optional[DatabaseConnection] = None,
) -> None:
    """Carga los datos en la base ejecutando los archivos sql.

    Recrea las tablas y ejecuta el archivo de cada tabla en el orden de
    TABLE_ORDER (no el del nombre de archivo), dentro de una transacción:
    si una sentencia falla no se carga ninguna. Los archivos se buscan
    como "<número>_<tabla>.sql" y se verifican todos antes de tocar la
    base.

    Args:
        sql_dir (str): Carpeta con los archivos sql generados por
            migrate_data.
        connection (Optional[DatabaseConnection]): Conexión a usar; por
            defecto, la de DatabaseConnection().

    Raises:
        FileNotFoundError: Si falta el archivo sql de alguna tabla.
    """
    sql_files: list[Path] = []
    for table_name in TABLE_ORDER:
        found = sorted(Path(sql_dir).glob(f"*_{table_name}.sql"))
        if not found:
            raise FileNotFoundError(
                f"Falta el archivo sql de la tabla '{table_name}' en "
                f"{sql_dir}."
            )
        sql_files.append(found[0])
    database = connection or DatabaseConnection()

    Base.metadata.drop_all(database.engine)
    Base.metadata.create_all(database.engine)

    with database.transaction() as session:
        for sql_file in sql_files:
            # Cada línea del archivo es una sentencia INSERT completa.
            statements = [
                line.strip()
                for line in sql_file.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            for statement in statements:
                # Se escapan los ":" para que text() no los tome como
                # parámetros.
                session.execute(text(statement.replace(":", r"\:")))
            print(f"{sql_file.name}: {len(statements)} sentencias "
                  f"ejecutadas")


if __name__ == "__main__":
    migrate_data(str(DEFAULT_CSV_DIR), str(DEFAULT_SQL_DIR))
