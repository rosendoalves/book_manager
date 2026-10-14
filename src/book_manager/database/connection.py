"""Conexión a la base de datos con SQLAlchemy."""

from pathlib import Path
from types import TracebackType
from typing import Any, Optional

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "book_manager.db"


class Transaction:
    """Context manager que confirma o revierte una sesión de trabajo.

    Al salir del bloque ``with`` sin errores confirma los cambios
    (commit); si ocurre una excepción los revierte (rollback) y la
    deja propagar. En ambos casos cierra la sesión.

    Ejemplo:
        with connection.transaction() as session:
            session.add(model)
    """

    def __init__(self, session: Session) -> None:
        """Guarda la sesión que se va a administrar.

        Args:
            session (Session): Sesión abierta de SQLAlchemy.
        """
        self.__session = session

    def __enter__(self) -> Session:
        """Entrega la sesión para usarla dentro del bloque ``with``.

        Returns:
            Session: La sesión administrada.
        """
        return self.__session

    def __exit__(
        self,
        exc_type: Optional[type[BaseException]],
        exc_value: Optional[BaseException],
        traceback: Optional[TracebackType],
    ) -> bool:
        """Confirma o revierte los cambios y cierra la sesión.

        Args:
            exc_type (Optional[type[BaseException]]): Tipo de la excepción
                ocurrida dentro del bloque, o None.
            exc_value (Optional[BaseException]): Excepción ocurrida, o None.
            traceback (Optional[TracebackType]): Traza de la excepción.

        Returns:
            bool: Siempre False, para que la excepción se propague.
        """
        try:
            if exc_type is None:
                self.__session.commit()
            else:
                self.__session.rollback()
        finally:
            self.__session.close()
        return False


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
        if self.__engine.dialect.name == "sqlite":
            event.listen(
                self.__engine, "connect", self._enable_sqlite_foreign_keys
            )
        self.__session_factory = sessionmaker(
            bind=self.__engine, expire_on_commit=False
        )

    @staticmethod
    def _enable_sqlite_foreign_keys(
        dbapi_connection: Any, connection_record: Any
    ) -> None:
        """Activa las claves foráneas en cada conexión nueva a SQLite.

        SQLite no controla las claves foráneas salvo que se le pida en
        cada conexión; sin esto aceptaría, por ejemplo, un libro con una
        editorial inexistente.

        Args:
            dbapi_connection (Any): Conexión de bajo nivel de SQLite.
            connection_record (Any): Registro del pool (no se usa).
        """
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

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

    def transaction(self) -> "Transaction":
        """Crea un context manager que agrupa operaciones en una transacción.

        Returns:
            Transaction: Context manager que entrega una sesión abierta.
        """
        return Transaction(self.new_session())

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
