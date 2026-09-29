"""Servicios de aplicación: reglas de negocio y coordinación de repositorios."""

import datetime
from typing import Generic, List, Optional, TypeVar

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
from book_manager.repositories.repositories import (
    IRepositorio,
    IRepositorioCotizacionDolar,
    IRepositorioStock,
)

T = TypeVar("T", bound=EntidadBase)


class ServicioCRUD(Generic[T]):
    """Coordina las operaciones CRUD de una entidad con su repositorio."""

    def __init__(self, repositorio: IRepositorio[T]) -> None:
        """Inicializa el servicio con el repositorio de la entidad."""
        self._repositorio = repositorio

    def crear(self, entidad: T) -> T:
        """Registra una entidad nueva."""
        return self._repositorio.crear(entidad)

    def leer_por_id(self, entidad_id: int) -> Optional[T]:
        """Busca una entidad por su identificador."""
        return self._repositorio.leer_por_id(entidad_id)

    def leer_todos(self) -> List[T]:
        """Devuelve todas las entidades registradas."""
        return self._repositorio.leer_todos()

    def actualizar(self, entidad: T) -> T:
        """Modifica una entidad existente."""
        return self._repositorio.actualizar(entidad)

    def eliminar(self, entidad_id: int) -> bool:
        """Elimina una entidad por su identificador."""
        return self._repositorio.eliminar(entidad_id)


class ServicioGenero(ServicioCRUD[Genero]):
    """Operaciones de aplicación para géneros literarios."""


class ServicioEditorial(ServicioCRUD[Editorial]):
    """Operaciones de aplicación para editoriales."""


class ServicioMoneda(ServicioCRUD[Moneda]):
    """Operaciones de aplicación para monedas."""


class ServicioTipoCotizacion(ServicioCRUD[TipoCotizacion]):
    """Operaciones de aplicación para tipos de cotización."""


class ServicioLibro(ServicioCRUD[Libro]):
    """Operaciones para libros, con validación de ISBN único."""

    def _validar_isbn_unico(self, libro: Libro) -> None:
        """Impide que dos libros compartan ISBN."""
        for existente in self.leer_todos():
            if existente.isbn == libro.isbn and existente.id != libro.id:
                raise ValueError(f"Ya existe un libro con ISBN {libro.isbn}.")

    def crear(self, entidad: Libro) -> Libro:
        """Registra un libro si su ISBN todavía no está en el catálogo."""
        self._validar_isbn_unico(entidad)
        return super().crear(entidad)

    def actualizar(self, entidad: Libro) -> Libro:
        """Actualiza un libro y conserva la unicidad de su ISBN."""
        self._validar_isbn_unico(entidad)
        return super().actualizar(entidad)


class ServicioPrecio(ServicioCRUD[Precio]):
    """Operaciones de aplicación para precios de libros."""


class ServicioStock:
    """Coordina consultas, persistencia y movimientos de stock."""

    def __init__(self, repositorio: IRepositorioStock) -> None:
        """Inicializa el servicio con el repositorio de stock."""
        self._repositorio = repositorio

    def crear(self, stock: Stock) -> Stock:
        """Registra el stock inicial de un libro."""
        return self._repositorio.crear(stock)

    def leer_por_libro(self, libro_id: int) -> Optional[Stock]:
        """Busca el stock asociado a un libro."""
        return self._repositorio.leer_por_libro(libro_id)

    def actualizar(self, stock: Stock) -> Stock:
        """Reemplaza el registro de stock de un libro."""
        return self._repositorio.actualizar(stock)

    def eliminar(self, libro_id: int) -> bool:
        """Elimina el registro de stock de un libro."""
        return self._repositorio.eliminar(libro_id)

    def ingresar(self, libro_id: int, unidades: int) -> Stock:
        """Incrementa el stock y persiste el nuevo valor."""
        stock = self._obtener_stock(libro_id)
        stock.ingresar(unidades)
        return self._repositorio.actualizar(stock)

    def retirar(self, libro_id: int, unidades: int) -> Stock:
        """Descuenta unidades disponibles y persiste el nuevo valor."""
        stock = self._obtener_stock(libro_id)
        stock.retirar(unidades)
        return self._repositorio.actualizar(stock)

    def _obtener_stock(self, libro_id: int) -> Stock:
        """Obtiene el stock o informa que el libro todavía no tiene registro."""
        stock = self._repositorio.leer_por_libro(libro_id)
        if stock is None:
            raise ValueError(f"No existe stock para el libro con ID {libro_id}.")
        return stock


class ServicioCotizacionDolar:
    """Coordina el CRUD y las consultas del histórico de cotizaciones."""

    def __init__(self, repositorio: IRepositorioCotizacionDolar) -> None:
        """Inicializa el servicio con el repositorio de cotizaciones."""
        self._repositorio = repositorio

    def crear(self, cotizacion: CotizacionDolar) -> CotizacionDolar:
        """Registra una cotización nueva."""
        return self._repositorio.crear(cotizacion)

    def leer_por_tipo_y_fecha(
        self, tipo_id: int, fecha: datetime.date
    ) -> Optional[CotizacionDolar]:
        """Busca la cotización de un tipo en una fecha específica."""
        return self._repositorio.leer_por_tipo_y_fecha(tipo_id, fecha)

    def leer_historico_por_tipo(self, tipo_id: int) -> List[CotizacionDolar]:
        """Devuelve el histórico cronológico de un tipo de cotización."""
        return self._repositorio.leer_historico_por_tipo(tipo_id)

    def leer_ultima_por_tipo(self, tipo_id: int) -> Optional[CotizacionDolar]:
        """Devuelve la cotización más reciente para un tipo, si existe."""
        historico = self.leer_historico_por_tipo(tipo_id)
        return historico[-1] if historico else None

    def actualizar(self, cotizacion: CotizacionDolar) -> CotizacionDolar:
        """Actualiza una cotización existente."""
        return self._repositorio.actualizar(cotizacion)

    def actualizar_valores(
        self,
        tipo_id: int,
        fecha: datetime.date,
        compra: float,
        venta: float,
    ) -> CotizacionDolar:
        """Valida y persiste los valores de una cotización existente."""
        cotizacion = self.leer_por_tipo_y_fecha(tipo_id, fecha)
        if cotizacion is None:
            raise ValueError("No existe una cotización para ese tipo y fecha.")
        cotizacion.actualizar_valores(compra, venta)
        return self._repositorio.actualizar(cotizacion)

    def eliminar(self, tipo_id: int, fecha: datetime.date) -> bool:
        """Elimina una cotización por su clave compuesta."""
        return self._repositorio.eliminar(tipo_id, fecha)
