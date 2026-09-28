"""Repositorios responsables de la persistencia de las entidades en archivos CSV."""

import abc
import csv
import datetime
from pathlib import Path
from typing import Any, ClassVar, Dict, Generic, List, Optional, Tuple, TypeVar

from book_manager.entities.entities import (
    CotizacionDolar,
    Editorial,
    EntidadBase,
    Genero,
    Libro,
    Moneda,
    Precio,
    Stock,
    TipoCotizacion,
)

T = TypeVar("T", bound=EntidadBase)
R = TypeVar("R", bound=EntidadBase)


class IRepositorio(abc.ABC, Generic[T]):
    """Interfaz para repositorios que manejan entidades con operaciones CRUD básicas."""

    @abc.abstractmethod
    def crear(self, entidad: T) -> T:
        """Crea una nueva entidad en el repositorio.

        Args:
            entidad (T): La entidad a crear.

        Returns:
            T: La entidad creada.

        Raises:
            ValueError: Si ya existe una entidad con el mismo ID.
        """

    @abc.abstractmethod
    def leer_por_id(self, id: int) -> Optional[T]:
        """Lee una entidad del repositorio por su ID.

        Args:
            id (int): El ID de la entidad a leer.

        Returns:
            Optional[T]: La entidad si se encuentra, None en caso contrario.
        """

    @abc.abstractmethod
    def leer_todos(self) -> List[T]:
        """Lee todas las entidades del repositorio.

        Returns:
            List[T]: Una lista de todas las entidades.
        """

    @abc.abstractmethod
    def actualizar(self, entidad: T) -> T:
        """Actualiza una entidad existente en el repositorio.

        Args:
            entidad (T): La entidad a actualizar (debe tener un ID existente).

        Returns:
            T: La entidad actualizada.

        Raises:
            ValueError: Si no se encuentra la entidad para actualizar.
        """

    @abc.abstractmethod
    def eliminar(self, id: int) -> bool:
        """Elimina una entidad del repositorio por su ID.

        Args:
            id (int): El ID de la entidad a eliminar.

        Returns:
            bool: True si la entidad fue eliminada, False si no se encontró.
        """


class IRepositorioStock(abc.ABC):
    """Interfaz para repositorios del tipo Stock."""

    @abc.abstractmethod
    def crear(self, stock: Stock) -> Stock:
        """Crea un nuevo registro de stock.

        Args:
            stock (Stock): El objeto Stock a crear.

        Returns:
            Stock: El objeto Stock creado.

        Raises:
            ValueError: Si ya existe un registro de stock para el mismo libro.
        """

    @abc.abstractmethod
    def leer_por_libro(self, libro_id: int) -> Optional[Stock]:
        """Lee un registro de stock por ID de libro.

        Args:
            libro_id (int): El ID del libro asociado al stock.

        Returns:
            Optional[Stock]: El objeto Stock si se encuentra, None en caso contrario.
        """

    @abc.abstractmethod
    def actualizar(self, stock: Stock) -> Stock:
        """Actualiza un registro de stock existente.

        Args:
            stock (Stock): El objeto Stock a actualizar (debe tener un libro_id existente).

        Returns:
            Stock: El objeto Stock actualizado.

        Raises:
            ValueError: Si no se encuentra el stock para actualizar.
        """

    @abc.abstractmethod
    def eliminar(self, libro_id: int) -> bool:
        """Elimina un registro de stock por ID de libro.

        Args:
            libro_id (int): El ID del libro asociado al stock a eliminar.

        Returns:
            bool: True si el stock fue eliminado, False si no se encontró.
        """


class IRepositorioCotizacionDolar(abc.ABC):
    """Interfaz para repositorios del tipo RepositorioCotizacionDolar."""

    @abc.abstractmethod
    def crear(self, cotizacion: CotizacionDolar) -> CotizacionDolar:
        """Crea una nueva cotización de dólar.

        Args:
            cotizacion (CotizacionDolar): El objeto CotizacionDolar a crear.

        Returns:
            CotizacionDolar: El objeto CotizacionDolar creado.

        Raises:
            ValueError: Si ya existe una cotización para el mismo tipo y fecha.
        """

    @abc.abstractmethod
    def leer_por_tipo_y_fecha(
        self, tipo_id: int, fecha: datetime.date
    ) -> Optional[CotizacionDolar]:
        """Lee una cotización de dólar por tipo y fecha.

        Args:
            tipo_id (int): El ID del tipo de cotización (e.g., 'Oficial', 'Blue').
            fecha (datetime.date): La fecha de la cotización.

        Returns:
            Optional[CotizacionDolar]: La cotización si se encuentra, None en caso contrario.
        """

    @abc.abstractmethod
    def leer_historico_por_tipo(self, tipo_id: int) -> List[CotizacionDolar]:
        """Lee el histórico de cotizaciones para un tipo específico.

        Args:
            tipo_id (int): El ID del tipo de cotización.

        Returns:
            List[CotizacionDolar]: Una lista de cotizaciones históricas para el tipo dado.
        """

    @abc.abstractmethod
    def actualizar(self, cotizacion: CotizacionDolar) -> CotizacionDolar:
        """Actualiza una cotización de dólar existente.

        Args:
            cotizacion (CotizacionDolar): El objeto CotizacionDolar a actualizar.

        Returns:
            CotizacionDolar: El objeto CotizacionDolar actualizado.
        """

    @abc.abstractmethod
    def eliminar(self, tipo_id: int, fecha: datetime.date) -> bool:
        """Elimina una cotización de dólar por tipo y fecha.

        Args:
            tipo_id (int): El ID del tipo de cotización.
            fecha (datetime.date): La fecha de la cotización a eliminar.

        Returns:
            bool: True si la cotización fue eliminada, False si no se encontró.
        """


class ArchivoCsv:
    """Lee y escribe un archivo CSV con encabezados fijos."""

    def __init__(self, ruta: Path, campos: List[str]) -> None:
        """Guarda la ruta del archivo y los nombres de sus columnas."""
        self._ruta = Path(ruta)
        self._campos = campos

    @property
    def ruta(self) -> Path:
        """Ruta del archivo CSV."""
        return self._ruta

    def leer(self) -> List[Dict[str, str]]:
        """Devuelve las filas del archivo; si todavía no existe, una lista vacía."""
        if not self._ruta.exists():
            return []
        with self._ruta.open(encoding="utf-8", newline="") as archivo:
            return list(csv.DictReader(archivo))

    def escribir(self, filas: List[Dict[str, Any]]) -> None:
        """Reescribe el archivo completo con las filas indicadas."""
        self._ruta.parent.mkdir(parents=True, exist_ok=True)
        with self._ruta.open("w", encoding="utf-8", newline="") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=self._campos)
            escritor.writeheader()
            escritor.writerows(filas)


def _obtener_relacion(repositorio: IRepositorio[R], id: int, nombre: str) -> R:
    """Busca una entidad relacionada por ID y falla si no existe."""
    entidad = repositorio.leer_por_id(id)
    if entidad is None:
        raise ValueError(f"No existe {nombre} con ID {id}.")
    return entidad


class RepositorioCsv(IRepositorio[T]):
    """Repositorio genérico que mantiene las entidades en memoria y las persiste en CSV."""

    CAMPOS: ClassVar[List[str]] = []

    def __init__(self, ruta: Path) -> None:
        """Carga en memoria las entidades existentes en el archivo CSV."""
        self._archivo = ArchivoCsv(ruta, self.CAMPOS)
        self._entidades: Dict[int, T] = {}
        for fila in self._archivo.leer():
            entidad = self._desde_fila(fila)
            self._entidades[entidad.id] = entidad

    @abc.abstractmethod
    def _desde_fila(self, fila: Dict[str, str]) -> T:
        """Construye una entidad a partir de una fila del CSV."""

    def _guardar(self) -> None:
        """Persiste todas las entidades en el archivo CSV."""
        self._archivo.escribir(
            [entidad.a_diccionario() for entidad in self._entidades.values()]
        )

    def siguiente_id(self) -> int:
        """Devuelve el próximo ID libre para una nueva entidad."""
        return max(self._entidades, default=0) + 1

    def crear(self, entidad: T) -> T:
        """Agrega la entidad si su ID no existe y la persiste."""
        if entidad.id in self._entidades:
            raise ValueError(f"Ya existe un registro con ID {entidad.id}.")
        self._entidades[entidad.id] = entidad
        self._guardar()
        return entidad

    def leer_por_id(self, id: int) -> Optional[T]:
        """Devuelve la entidad con ese ID o None."""
        return self._entidades.get(id)

    def leer_todos(self) -> List[T]:
        """Devuelve todas las entidades ordenadas por ID."""
        return [self._entidades[clave] for clave in sorted(self._entidades)]

    def actualizar(self, entidad: T) -> T:
        """Reemplaza la entidad existente con el mismo ID y persiste el cambio."""
        if entidad.id not in self._entidades:
            raise ValueError(f"No existe un registro con ID {entidad.id}.")
        self._entidades[entidad.id] = entidad
        self._guardar()
        return entidad

    def eliminar(self, id: int) -> bool:
        """Elimina la entidad con ese ID y persiste el cambio."""
        if self._entidades.pop(id, None) is None:
            return False
        self._guardar()
        return True


class RepositorioGenero(RepositorioCsv[Genero]):
    """Persistencia de géneros literarios."""

    CAMPOS = ["id", "nombre", "descripcion"]

    def _desde_fila(self, fila: Dict[str, str]) -> Genero:
        """Construye un Genero desde una fila del CSV."""
        return Genero(int(fila["id"]), fila["nombre"], fila["descripcion"])


class RepositorioEditorial(RepositorioCsv[Editorial]):
    """Persistencia de editoriales."""

    CAMPOS = ["id", "nombre", "pais", "contacto"]

    def _desde_fila(self, fila: Dict[str, str]) -> Editorial:
        """Construye una Editorial desde una fila del CSV."""
        return Editorial(int(fila["id"]), fila["nombre"], fila["pais"], fila["contacto"])


class RepositorioMoneda(RepositorioCsv[Moneda]):
    """Persistencia de monedas."""

    CAMPOS = ["id", "codigo", "nombre", "simbolo"]

    def _desde_fila(self, fila: Dict[str, str]) -> Moneda:
        """Construye una Moneda desde una fila del CSV."""
        return Moneda(int(fila["id"]), fila["codigo"], fila["nombre"], fila["simbolo"])


class RepositorioTipoCotizacion(RepositorioCsv[TipoCotizacion]):
    """Persistencia de tipos de cotización del dólar."""

    CAMPOS = ["id", "nombre", "descripcion"]

    def _desde_fila(self, fila: Dict[str, str]) -> TipoCotizacion:
        """Construye un TipoCotizacion desde una fila del CSV."""
        return TipoCotizacion(int(fila["id"]), fila["nombre"], fila["descripcion"])


class RepositorioLibro(RepositorioCsv[Libro]):
    """Persistencia de libros, resolviendo su editorial y su género."""

    CAMPOS = [
        "id",
        "isbn",
        "titulo",
        "autor",
        "anio_publicacion",
        "editorial_id",
        "genero_id",
    ]

    def __init__(
        self,
        ruta: Path,
        repo_editorial: IRepositorio[Editorial],
        repo_genero: IRepositorio[Genero],
    ) -> None:
        """Recibe los repositorios necesarios para reconstruir las relaciones."""
        self._repo_editorial = repo_editorial
        self._repo_genero = repo_genero
        super().__init__(ruta)

    def _desde_fila(self, fila: Dict[str, str]) -> Libro:
        """Construye un Libro desde una fila del CSV."""
        return Libro(
            int(fila["id"]),
            fila["isbn"],
            fila["titulo"],
            fila["autor"],
            int(fila["anio_publicacion"]),
            _obtener_relacion(self._repo_editorial, int(fila["editorial_id"]), "editorial"),
            _obtener_relacion(self._repo_genero, int(fila["genero_id"]), "género"),
        )


class RepositorioPrecio(RepositorioCsv[Precio]):
    """Persistencia de precios, resolviendo su libro y su moneda."""

    CAMPOS = ["id", "libro_id", "moneda_id", "monto"]

    def __init__(
        self,
        ruta: Path,
        repo_libro: IRepositorio[Libro],
        repo_moneda: IRepositorio[Moneda],
    ) -> None:
        """Recibe los repositorios necesarios para reconstruir las relaciones."""
        self._repo_libro = repo_libro
        self._repo_moneda = repo_moneda
        super().__init__(ruta)

    def _desde_fila(self, fila: Dict[str, str]) -> Precio:
        """Construye un Precio desde una fila del CSV."""
        return Precio(
            int(fila["id"]),
            _obtener_relacion(self._repo_libro, int(fila["libro_id"]), "libro"),
            _obtener_relacion(self._repo_moneda, int(fila["moneda_id"]), "moneda"),
            float(fila["monto"]),
        )


class RepositorioStock(IRepositorioStock):
    """Persistencia del stock, identificado por el ID del libro."""

    CAMPOS: ClassVar[List[str]] = ["libro_id", "cantidad"]

    def __init__(self, ruta: Path, repo_libro: IRepositorio[Libro]) -> None:
        """Carga el stock existente resolviendo cada libro."""
        self._archivo = ArchivoCsv(ruta, self.CAMPOS)
        self._stocks: Dict[int, Stock] = {}
        for fila in self._archivo.leer():
            libro = _obtener_relacion(repo_libro, int(fila["libro_id"]), "libro")
            self._stocks[libro.id] = Stock(libro, int(fila["cantidad"]))

    def _guardar(self) -> None:
        """Persiste todo el stock en el archivo CSV."""
        self._archivo.escribir([stock.a_diccionario() for stock in self._stocks.values()])

    def crear(self, stock: Stock) -> Stock:
        """Agrega el stock de un libro si todavía no tiene uno."""
        if stock.libro_id in self._stocks:
            raise ValueError(f"Ya existe stock para el libro con ID {stock.libro_id}.")
        self._stocks[stock.libro_id] = stock
        self._guardar()
        return stock

    def leer_por_libro(self, libro_id: int) -> Optional[Stock]:
        """Devuelve el stock del libro o None."""
        return self._stocks.get(libro_id)

    def leer_todos(self) -> List[Stock]:
        """Devuelve todo el stock ordenado por ID de libro."""
        return [self._stocks[clave] for clave in sorted(self._stocks)]

    def actualizar(self, stock: Stock) -> Stock:
        """Reemplaza el stock existente del libro y persiste el cambio."""
        if stock.libro_id not in self._stocks:
            raise ValueError(f"No existe stock para el libro con ID {stock.libro_id}.")
        self._stocks[stock.libro_id] = stock
        self._guardar()
        return stock

    def eliminar(self, libro_id: int) -> bool:
        """Elimina el stock del libro y persiste el cambio."""
        if self._stocks.pop(libro_id, None) is None:
            return False
        self._guardar()
        return True


class RepositorioCotizacionDolar(IRepositorioCotizacionDolar):
    """Persistencia del histórico de cotizaciones, identificadas por tipo y fecha."""

    CAMPOS: ClassVar[List[str]] = ["tipo_id", "fecha", "compra", "venta"]

    def __init__(self, ruta: Path, repo_tipo: IRepositorio[TipoCotizacion]) -> None:
        """Carga las cotizaciones existentes resolviendo cada tipo."""
        self._archivo = ArchivoCsv(ruta, self.CAMPOS)
        self._cotizaciones: Dict[Tuple[int, datetime.date], CotizacionDolar] = {}
        for fila in self._archivo.leer():
            tipo = _obtener_relacion(repo_tipo, int(fila["tipo_id"]), "tipo de cotización")
            cotizacion = CotizacionDolar(
                tipo,
                datetime.date.fromisoformat(fila["fecha"]),
                float(fila["compra"]),
                float(fila["venta"]),
            )
            self._cotizaciones[(cotizacion.tipo_id, cotizacion.fecha)] = cotizacion

    def _guardar(self) -> None:
        """Persiste todas las cotizaciones ordenadas por fecha y tipo."""
        self._archivo.escribir(
            [cotizacion.a_diccionario() for cotizacion in self.leer_todos()]
        )

    def crear(self, cotizacion: CotizacionDolar) -> CotizacionDolar:
        """Agrega la cotización si no existe otra del mismo tipo y fecha."""
        clave = (cotizacion.tipo_id, cotizacion.fecha)
        if clave in self._cotizaciones:
            raise ValueError("Ya existe una cotización para ese tipo y fecha.")
        self._cotizaciones[clave] = cotizacion
        self._guardar()
        return cotizacion

    def leer_por_tipo_y_fecha(
        self, tipo_id: int, fecha: datetime.date
    ) -> Optional[CotizacionDolar]:
        """Devuelve la cotización del tipo y fecha indicados o None."""
        return self._cotizaciones.get((tipo_id, fecha))

    def leer_historico_por_tipo(self, tipo_id: int) -> List[CotizacionDolar]:
        """Devuelve las cotizaciones de un tipo ordenadas por fecha."""
        return sorted(
            (c for c in self._cotizaciones.values() if c.tipo_id == tipo_id),
            key=lambda cotizacion: cotizacion.fecha,
        )

    def leer_todos(self) -> List[CotizacionDolar]:
        """Devuelve todas las cotizaciones ordenadas por fecha y tipo."""
        return sorted(
            self._cotizaciones.values(),
            key=lambda cotizacion: (cotizacion.fecha, cotizacion.tipo_id),
        )

    def actualizar(self, cotizacion: CotizacionDolar) -> CotizacionDolar:
        """Reemplaza la cotización existente del mismo tipo y fecha."""
        clave = (cotizacion.tipo_id, cotizacion.fecha)
        if clave not in self._cotizaciones:
            raise ValueError("No existe una cotización para ese tipo y fecha.")
        self._cotizaciones[clave] = cotizacion
        self._guardar()
        return cotizacion

    def eliminar(self, tipo_id: int, fecha: datetime.date) -> bool:
        """Elimina la cotización del tipo y fecha indicados."""
        if self._cotizaciones.pop((tipo_id, fecha), None) is None:
            return False
        self._guardar()
        return True
