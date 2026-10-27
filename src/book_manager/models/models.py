"""Modelos ORM de las tablas del sistema.

Las validaciones siguen en las entidades; los modelos solo definen
columnas, claves, restricciones y relaciones.
"""

import datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Engine,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _money() -> Numeric:
    """Tipo para importes: dos decimales, leídos como float."""
    return Numeric(14, 2, asdecimal=False)


class Base(DeclarativeBase):
    """Clase base de la que heredan todos los modelos."""


class GenreModel(Base):
    """Tabla de géneros literarios."""

    __tablename__ = "genres"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(
        String(255), nullable=False, default=""
    )

    books: Mapped[list["BookModel"]] = relationship(back_populates="genre")


class PublisherModel(Base):
    """Tabla de editoriales."""

    __tablename__ = "publishers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    country: Mapped[str] = mapped_column(String(100), nullable=False)
    contact: Mapped[str] = mapped_column(
        String(255), nullable=False, default=""
    )

    books: Mapped[list["BookModel"]] = relationship(
        back_populates="publisher"
    )


class CurrencyModel(Base):
    """Tabla de monedas, identificadas por su código ISO de 3 letras."""

    __tablename__ = "currencies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(3), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    symbol: Mapped[str] = mapped_column(String(10), nullable=False)

    prices: Mapped[list["PriceModel"]] = relationship(
        back_populates="currency"
    )


class ExchangeRateTypeModel(Base):
    """Tabla de tipos de cotización del dólar (Oficial, Blue, etc.)."""

    __tablename__ = "exchange_rate_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(
        String(255), nullable=False, default=""
    )

    rates: Mapped[list["DollarRateModel"]] = relationship(
        back_populates="rate_type"
    )


class BookModel(Base):
    """Tabla de libros; cada libro tiene una editorial y un género."""

    __tablename__ = "books"
    __table_args__ = (
        CheckConstraint(
            "publication_year >= 1450", name="ck_books_publication_year"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    isbn: Mapped[str] = mapped_column(String(13), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    author: Mapped[str] = mapped_column(String(255), nullable=False)
    publication_year: Mapped[int] = mapped_column(Integer, nullable=False)
    publisher_id: Mapped[int] = mapped_column(
        ForeignKey("publishers.id", ondelete="RESTRICT"), nullable=False
    )
    genre_id: Mapped[int] = mapped_column(
        ForeignKey("genres.id", ondelete="RESTRICT"), nullable=False
    )

    publisher: Mapped[PublisherModel] = relationship(back_populates="books")
    genre: Mapped[GenreModel] = relationship(back_populates="books")
    prices: Mapped[list["PriceModel"]] = relationship(back_populates="book")
    stock: Mapped["StockModel"] = relationship(back_populates="book")
    web_prices: Mapped[list["WebPriceModel"]] = relationship(
        back_populates="book"
    )


class PriceModel(Base):
    """Tabla de precios; un libro tiene un solo precio por moneda."""

    __tablename__ = "prices"
    __table_args__ = (
        UniqueConstraint(
            "book_id", "currency_id", name="uq_prices_book_currency"
        ),
        CheckConstraint("amount >= 0", name="ck_prices_amount"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="RESTRICT"), nullable=False
    )
    currency_id: Mapped[int] = mapped_column(
        ForeignKey("currencies.id", ondelete="RESTRICT"), nullable=False
    )
    amount: Mapped[float] = mapped_column(_money(), nullable=False)

    book: Mapped[BookModel] = relationship(back_populates="prices")
    currency: Mapped[CurrencyModel] = relationship(back_populates="prices")


class WebPriceModel(Base):
    """Tabla de datos extraídos de la web de Cúspide para cada libro."""

    __tablename__ = "web_prices"
    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_web_prices_price"),
        CheckConstraint("price_usd >= 0", name="ck_web_prices_price_usd"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="RESTRICT"), nullable=False
    )
    price: Mapped[float] = mapped_column(_money(), nullable=False)
    price_usd: Mapped[float] = mapped_column(
        _money(), nullable=False, default=0
    )
    image_url: Mapped[str] = mapped_column(
        String(500), nullable=False, default=""
    )
    payment_methods: Mapped[str] = mapped_column(
        Text, nullable=False, default=""
    )
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    extracted_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, nullable=False
    )

    book: Mapped[BookModel] = relationship(back_populates="web_prices")


class StockModel(Base):
    """Tabla de stock; una fila por libro, con su cantidad disponible."""

    __tablename__ = "stocks"
    __table_args__ = (
        CheckConstraint("quantity >= 0", name="ck_stocks_quantity"),
    )

    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="RESTRICT"), primary_key=True
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    book: Mapped[BookModel] = relationship(back_populates="stock")


class DollarRateModel(Base):
    """Tabla de cotizaciones del dólar; una por tipo y por día."""

    __tablename__ = "dollar_rates"
    __table_args__ = (
        CheckConstraint("buy >= 0", name="ck_dollar_rates_buy"),
        CheckConstraint("sell >= buy", name="ck_dollar_rates_sell"),
    )

    rate_type_id: Mapped[int] = mapped_column(
        ForeignKey("exchange_rate_types.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    date: Mapped[datetime.date] = mapped_column(Date, primary_key=True)
    buy: Mapped[float] = mapped_column(_money(), nullable=False)
    sell: Mapped[float] = mapped_column(_money(), nullable=False)

    rate_type: Mapped[ExchangeRateTypeModel] = relationship(
        back_populates="rates"
    )


class AuditModel(Base):
    """Tabla de auditoría: una fila por cada operación del sistema."""

    __tablename__ = "audits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    date: Mapped[datetime.datetime] = mapped_column(
        DateTime, nullable=False
    )
    details: Mapped[str] = mapped_column(Text, nullable=False, default="")


def create_tables(engine: Engine) -> None:
    """Crea las tablas que todavía no existen.

    Args:
        engine (Engine): Motor de la base de datos.
    """
    Base.metadata.create_all(engine)


# Alias en español usados por la validación de la consigna.
GeneroModel = GenreModel
EditorialModel = PublisherModel
MonedaModel = CurrencyModel
TipoCotizacionModel = ExchangeRateTypeModel
LibroModel = BookModel
PrecioModel = PriceModel
PrecioWebModel = WebPriceModel
CotizacionDolarModel = DollarRateModel
AuditoriaModel = AuditModel
