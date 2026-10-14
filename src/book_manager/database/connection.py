"""Conexión a la base de datos con SQLAlchemy."""

from pathlib import Path

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "book_manager.db"


class DatabaseConnection:
    """Administra el motor y las sesiones de la base de datos.

    Por defecto usa un archivo SQLite dentro del paquete ``database``,
    pero acepta cualquier URL de conexión soportada por SQLAlchemy.
    """

    def __init__(self, url: str = "", echo: bool = False) -> None:
        """Crea el motor de la base de datos y la fábrica de sesiones.

        Args:
            url (str): URL de conexión. Si está vacía se usa el archivo
                SQLite por defecto.
            echo (bool): Si es True, muestra en consola el SQL ejecutado.
        """
        self.__url = url or f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"
        self.__engine = create_engine(self.__url, echo=echo)
        self.__session_factory = sessionmaker(
            bind=self.__engine, expire_on_commit=False
        )

    @property
    def url(self) -> str:
        """str: URL de conexión a la base de datos."""
        return self.__url

    @property
    def engine(self) -> Engine:
        """Engine: Motor de SQLAlchemy asociado a la conexión."""
        return self.__engine

    def new_session(self) -> Session:
        """Abre una nueva sesión de trabajo con la base de datos.

        Returns:
            Session: Sesión nueva; quien la abre debe cerrarla.
        """
        return self.__session_factory()

    def test_connection(self) -> bool:
        """Verifica que la base de datos responda a una consulta simple.

        Returns:
            bool: True si la consulta se ejecutó correctamente.
        """
        with self.__engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True

    def close(self) -> None:
        """Libera las conexiones abiertas por el motor."""
        self.__engine.dispose()

    def __str__(self) -> str:
        """Devuelve una descripción legible de la conexión."""
        return f"Conexión a {self.__engine.url.render_as_string()}"
