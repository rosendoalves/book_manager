"""Conexión a la base de datos con SQLAlchemy."""

import os
from importlib.util import find_spec
from pathlib import Path
from types import TracebackType
from typing import Any, Optional
from urllib.parse import quote_plus

from dotenv import find_dotenv, load_dotenv
from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "book_manager.db"


class Transaction:
    """Context manager que hace commit al terminar o rollback si falla.

    Ejemplo:
        with connection.transaction() as session:
            session.add(model)
    """

    def __init__(self, session: Session) -> None:
        """Guarda la sesión a administrar.

        Args:
            session (Session): Sesión abierta de SQLAlchemy.
        """
        self.__session = session

    def __enter__(self) -> Session:
        """Devuelve la sesión para usarla en el bloque with."""
        return self.__session

    def __exit__(
        self,
        exc_type: Optional[type[BaseException]],
        exc_value: Optional[BaseException],
        traceback: Optional[TracebackType],
    ) -> bool:
        """Confirma o revierte los cambios y cierra la sesión.

        Args:
            exc_type (Optional[type[BaseException]]): Tipo de la excepción,
                o None si no hubo error.
            exc_value (Optional[BaseException]): Excepción ocurrida.
            traceback (Optional[TracebackType]): Traza de la excepción.

        Returns:
            bool: False, para que la excepción no se silencie.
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

    Usa la URL recibida, la variable DATABASE_URL o, si no hay ninguna,
    un archivo SQLite local.
    """

    # Texto que Supabase pone en la URL en lugar de la contraseña.
    PASSWORD_PLACEHOLDER: str = "[YOUR-PASSWORD]"

    def __init__(self, url: str = "", echo: bool = False) -> None:
        """Crea el motor y la fábrica de sesiones.

        Args:
            url (str): URL de conexión; vacía para tomarla del entorno.
            echo (bool): Si es True, muestra el SQL ejecutado.
        """
        self.__url = (
            url
            or self._url_from_env()
            or f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"
        )
        self.__engine = create_engine(self.__url, echo=echo)
        if self.__engine.dialect.name == "sqlite":
            event.listen(
                self.__engine, "connect", self._enable_sqlite_foreign_keys
            )
        self.__session_factory = sessionmaker(
            bind=self.__engine, expire_on_commit=False
        )

    @classmethod
    def _url_from_env(cls) -> str:
        """Arma la URL con DATABASE_URL (.env) y DB_PASSWORD (.env.local).

        Returns:
            str: La URL completa, o vacía si DATABASE_URL no está definida.
        """
        load_dotenv(find_dotenv(".env.local", usecwd=True))
        load_dotenv(find_dotenv(".env", usecwd=True))
        url = os.getenv("DATABASE_URL", "").strip()
        password = os.getenv("DB_PASSWORD", "")
        if cls.PASSWORD_PLACEHOLDER in url:
            if not password:
                raise ValueError(
                    "Falta DB_PASSWORD para completar la URL de la base."
                )
            url = url.replace(cls.PASSWORD_PLACEHOLDER, quote_plus(password))
        for scheme in ("postgresql://", "postgres://"):
            if url.startswith(scheme):
                driver = cls._postgres_driver()
                url = f"postgresql+{driver}://{url[len(scheme):]}"
        return url

    @staticmethod
    def _postgres_driver() -> str:
        """Devuelve el driver de PostgreSQL instalado: psycopg o psycopg2."""
        return "psycopg" if find_spec("psycopg") else "psycopg2"

    @staticmethod
    def _enable_sqlite_foreign_keys(
        dbapi_connection: Any, connection_record: Any
    ) -> None:
        """Activa las claves foráneas, que SQLite trae apagadas.

        Args:
            dbapi_connection (Any): Conexión de bajo nivel de SQLite.
            connection_record (Any): Registro del pool (no se usa).
        """
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    @property
    def url(self) -> str:
        """URL de conexión a la base de datos."""
        return self.__url

    @property
    def engine(self) -> Engine:
        """Motor de SQLAlchemy de la conexión."""
        return self.__engine

    def new_session(self) -> Session:
        """Abre una sesión nueva; quien la abre debe cerrarla."""
        return self.__session_factory()

    def transaction(self) -> "Transaction":
        """Abre una sesión dentro de una transacción."""
        return Transaction(self.new_session())

    def test_connection(self) -> bool:
        """Devuelve True si la base responde a un SELECT 1."""
        with self.__engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True

    def close(self) -> None:
        """Libera las conexiones abiertas."""
        self.__engine.dispose()

    def __str__(self) -> str:
        """Muestra la URL con la contraseña oculta."""
        return f"Conexión a {self.__engine.url.render_as_string()}"


# Alias en español usados por la validación de la consigna.
ConexionDB = DatabaseConnection
