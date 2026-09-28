"""Entidades del dominio del sistema de gestión de la librería."""

import abc
import datetime
from typing import Any


def _validar_texto(valor: str, campo: str) -> str:
    """Valida que el valor sea un texto no vacío y lo devuelve sin espacios extremos."""
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"El campo '{campo}' no puede estar vacío.")
    return valor.strip()


def _validar_entero_positivo(valor: int, campo: str) -> int:
    """Valida que el valor sea un entero mayor a cero."""
    if not isinstance(valor, int) or isinstance(valor, bool) or valor <= 0:
        raise ValueError(f"El campo '{campo}' debe ser un entero mayor a cero.")
    return valor


def _validar_monto(valor: float, campo: str) -> float:
    """Valida que el valor sea un número mayor o igual a cero."""
    if not isinstance(valor, (int, float)) or isinstance(valor, bool) or valor < 0:
        raise ValueError(f"El campo '{campo}' debe ser un número mayor o igual a cero.")
    return round(float(valor), 2)


class EntidadBase(abc.ABC):
    """Clase base abstracta para las entidades identificadas por un ID numérico."""

    def __init__(self, id: int) -> None:
        """Inicializa la entidad con su ID, que no puede modificarse luego."""
        self._id = _validar_entero_positivo(id, "id")

    @property
    def id(self) -> int:
        """Identificador único de la entidad (solo lectura)."""
        return self._id

    @abc.abstractmethod
    def a_diccionario(self) -> dict[str, Any]:
        """Devuelve la entidad como diccionario, con las relaciones expresadas por ID."""

    def __eq__(self, otro: object) -> bool:
        """Dos entidades son iguales si son del mismo tipo y tienen el mismo ID."""
        return isinstance(otro, type(self)) and self._id == otro.id

    def __hash__(self) -> int:
        """Permite usar las entidades en sets y como claves de diccionarios."""
        return hash((type(self).__name__, self._id))


class Genero(EntidadBase):
    """Categoría literaria a la que pertenece un libro."""

    def __init__(self, id: int, nombre: str, descripcion: str = "") -> None:
        """Crea un género con su nombre y una descripción opcional."""
        super().__init__(id)
        self.nombre = nombre
        self.descripcion = descripcion

    @property
    def nombre(self) -> str:
        """Nombre del género (novela, ensayo, infantil, etc.)."""
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = _validar_texto(valor, "nombre")

    @property
    def descripcion(self) -> str:
        """Descripción breve del género."""
        return self._descripcion

    @descripcion.setter
    def descripcion(self, valor: str) -> None:
        self._descripcion = valor.strip() if valor else ""

    def a_diccionario(self) -> dict[str, Any]:
        """Devuelve el género como diccionario."""
        return {"id": self.id, "nombre": self.nombre, "descripcion": self.descripcion}

    def __str__(self) -> str:
        """Representación legible del género."""
        return self.nombre


class Editorial(EntidadBase):
    """Proveedor o distribuidora que provee los libros a la librería."""

    def __init__(self, id: int, nombre: str, pais: str, contacto: str = "") -> None:
        """Crea una editorial con su nombre, país y un contacto opcional."""
        super().__init__(id)
        self.nombre = nombre
        self.pais = pais
        self.contacto = contacto

    @property
    def nombre(self) -> str:
        """Nombre de la editorial."""
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = _validar_texto(valor, "nombre")

    @property
    def pais(self) -> str:
        """País de origen de la editorial."""
        return self._pais

    @pais.setter
    def pais(self, valor: str) -> None:
        self._pais = _validar_texto(valor, "pais")

    @property
    def contacto(self) -> str:
        """Email o teléfono de contacto del proveedor."""
        return self._contacto

    @contacto.setter
    def contacto(self, valor: str) -> None:
        self._contacto = valor.strip() if valor else ""

    def a_diccionario(self) -> dict[str, Any]:
        """Devuelve la editorial como diccionario."""
        return {
            "id": self.id,
            "nombre": self.nombre,
            "pais": self.pais,
            "contacto": self.contacto,
        }

    def __str__(self) -> str:
        """Representación legible de la editorial."""
        return f"{self.nombre} ({self.pais})"


class Moneda(EntidadBase):
    """Moneda en la que se puede expresar un precio (ARS, USD, etc.)."""

    def __init__(self, id: int, codigo: str, nombre: str, simbolo: str) -> None:
        """Crea una moneda con su código ISO de tres letras, nombre y símbolo."""
        super().__init__(id)
        self.codigo = codigo
        self.nombre = nombre
        self.simbolo = simbolo

    @property
    def codigo(self) -> str:
        """Código ISO 4217 de la moneda, por ejemplo ARS o USD."""
        return self._codigo

    @codigo.setter
    def codigo(self, valor: str) -> None:
        codigo = _validar_texto(valor, "codigo").upper()
        if len(codigo) != 3 or not codigo.isalpha():
            raise ValueError("El código de moneda debe tener 3 letras (por ejemplo, USD).")
        self._codigo = codigo

    @property
    def nombre(self) -> str:
        """Nombre de la moneda."""
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = _validar_texto(valor, "nombre")

    @property
    def simbolo(self) -> str:
        """Símbolo con el que se muestra la moneda, por ejemplo $ o US$."""
        return self._simbolo

    @simbolo.setter
    def simbolo(self, valor: str) -> None:
        self._simbolo = _validar_texto(valor, "simbolo")

    def a_diccionario(self) -> dict[str, Any]:
        """Devuelve la moneda como diccionario."""
        return {
            "id": self.id,
            "codigo": self.codigo,
            "nombre": self.nombre,
            "simbolo": self.simbolo,
        }

    def __str__(self) -> str:
        """Representación legible de la moneda."""
        return f"{self.codigo} ({self.simbolo})"


class TipoCotizacion(EntidadBase):
    """Tipo de cotización del dólar (Oficial, Blue, MEP, etc.)."""

    def __init__(self, id: int, nombre: str, descripcion: str = "") -> None:
        """Crea un tipo de cotización con su nombre y una descripción opcional."""
        super().__init__(id)
        self.nombre = nombre
        self.descripcion = descripcion

    @property
    def nombre(self) -> str:
        """Nombre del tipo de cotización."""
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = _validar_texto(valor, "nombre")

    @property
    def descripcion(self) -> str:
        """Descripción breve del tipo de cotización."""
        return self._descripcion

    @descripcion.setter
    def descripcion(self, valor: str) -> None:
        self._descripcion = valor.strip() if valor else ""

    def a_diccionario(self) -> dict[str, Any]:
        """Devuelve el tipo de cotización como diccionario."""
        return {"id": self.id, "nombre": self.nombre, "descripcion": self.descripcion}

    def __str__(self) -> str:
        """Representación legible del tipo de cotización."""
        return self.nombre


class Libro(EntidadBase):
    """Título del catálogo de la librería."""

    def __init__(
        self,
        id: int,
        isbn: str,
        titulo: str,
        autor: str,
        anio_publicacion: int,
        editorial: Editorial,
        genero: Genero,
    ) -> None:
        """Crea un libro relacionado con su editorial y su género."""
        super().__init__(id)
        self.isbn = isbn
        self.titulo = titulo
        self.autor = autor
        self.anio_publicacion = anio_publicacion
        self.editorial = editorial
        self.genero = genero

    @property
    def isbn(self) -> str:
        """ISBN del libro, de 10 o 13 caracteres, sin guiones."""
        return self._isbn

    @isbn.setter
    def isbn(self, valor: str) -> None:
        isbn = _validar_texto(valor, "isbn").replace("-", "").replace(" ", "").upper()
        cuerpo, control = isbn[:-1], isbn[-1:]
        control_valido = control.isdigit() or (len(isbn) == 10 and control == "X")
        if len(isbn) not in (10, 13) or not cuerpo.isdigit() or not control_valido:
            raise ValueError("El ISBN debe tener 10 o 13 dígitos.")
        self._isbn = isbn

    @property
    def titulo(self) -> str:
        """Título del libro."""
        return self._titulo

    @titulo.setter
    def titulo(self, valor: str) -> None:
        self._titulo = _validar_texto(valor, "titulo")

    @property
    def autor(self) -> str:
        """Autor o autores del libro."""
        return self._autor

    @autor.setter
    def autor(self, valor: str) -> None:
        self._autor = _validar_texto(valor, "autor")

    @property
    def anio_publicacion(self) -> int:
        """Año de publicación, entre 1450 y el año actual."""
        return self._anio_publicacion

    @anio_publicacion.setter
    def anio_publicacion(self, valor: int) -> None:
        anio_actual = datetime.date.today().year
        if not isinstance(valor, int) or not 1450 <= valor <= anio_actual:
            raise ValueError(f"El año de publicación debe estar entre 1450 y {anio_actual}.")
        self._anio_publicacion = valor

    @property
    def editorial(self) -> Editorial:
        """Editorial que provee el libro."""
        return self._editorial

    @editorial.setter
    def editorial(self, valor: Editorial) -> None:
        if not isinstance(valor, Editorial):
            raise TypeError("La editorial debe ser un objeto Editorial.")
        self._editorial = valor

    @property
    def genero(self) -> Genero:
        """Género literario del libro."""
        return self._genero

    @genero.setter
    def genero(self, valor: Genero) -> None:
        if not isinstance(valor, Genero):
            raise TypeError("El género debe ser un objeto Genero.")
        self._genero = valor

    def a_diccionario(self) -> dict[str, Any]:
        """Devuelve el libro como diccionario, con editorial y género por ID."""
        return {
            "id": self.id,
            "isbn": self.isbn,
            "titulo": self.titulo,
            "autor": self.autor,
            "anio_publicacion": self.anio_publicacion,
            "editorial_id": self.editorial.id,
            "genero_id": self.genero.id,
        }

    def __str__(self) -> str:
        """Representación legible del libro."""
        return f"{self.titulo} - {self.autor} ({self.editorial.nombre})"


class Precio(EntidadBase):
    """Valor monetario de un libro expresado en una moneda determinada."""

    def __init__(self, id: int, libro: Libro, moneda: Moneda, monto: float) -> None:
        """Crea un precio para un libro en una moneda."""
        super().__init__(id)
        self.libro = libro
        self.moneda = moneda
        self.monto = monto

    @property
    def libro(self) -> Libro:
        """Libro al que corresponde el precio."""
        return self._libro

    @libro.setter
    def libro(self, valor: Libro) -> None:
        if not isinstance(valor, Libro):
            raise TypeError("El libro debe ser un objeto Libro.")
        self._libro = valor

    @property
    def moneda(self) -> Moneda:
        """Moneda en la que está expresado el precio."""
        return self._moneda

    @moneda.setter
    def moneda(self, valor: Moneda) -> None:
        if not isinstance(valor, Moneda):
            raise TypeError("La moneda debe ser un objeto Moneda.")
        self._moneda = valor

    @property
    def monto(self) -> float:
        """Importe del precio, redondeado a dos decimales."""
        return self._monto

    @monto.setter
    def monto(self, valor: float) -> None:
        self._monto = _validar_monto(valor, "monto")

    def a_diccionario(self) -> dict[str, Any]:
        """Devuelve el precio como diccionario, con libro y moneda por ID."""
        return {
            "id": self.id,
            "libro_id": self.libro.id,
            "moneda_id": self.moneda.id,
            "monto": self.monto,
        }

    def __str__(self) -> str:
        """Representación legible del precio."""
        return f"{self.moneda.simbolo} {self.monto:,.2f}"


class Stock:
    """Cantidad disponible de un libro. Se identifica por el libro, no por un ID propio."""

    def __init__(self, libro: Libro, cantidad: int = 0) -> None:
        """Crea el registro de stock de un libro."""
        if not isinstance(libro, Libro):
            raise TypeError("El libro debe ser un objeto Libro.")
        self._libro = libro
        self.cantidad = cantidad

    @property
    def libro(self) -> Libro:
        """Libro al que corresponde el stock (solo lectura)."""
        return self._libro

    @property
    def libro_id(self) -> int:
        """ID del libro, usado como clave del stock."""
        return self._libro.id

    @property
    def cantidad(self) -> int:
        """Unidades disponibles, nunca negativas."""
        return self._cantidad

    @cantidad.setter
    def cantidad(self, valor: int) -> None:
        if not isinstance(valor, int) or isinstance(valor, bool) or valor < 0:
            raise ValueError("La cantidad debe ser un entero mayor o igual a cero.")
        self._cantidad = valor

    def ingresar(self, unidades: int) -> None:
        """Suma unidades al stock."""
        self.cantidad = self._cantidad + _validar_entero_positivo(unidades, "unidades")

    def retirar(self, unidades: int) -> None:
        """Descuenta unidades del stock si hay disponibilidad suficiente."""
        unidades = _validar_entero_positivo(unidades, "unidades")
        if unidades > self._cantidad:
            raise ValueError(f"Stock insuficiente: hay {self._cantidad} unidades.")
        self.cantidad = self._cantidad - unidades

    def hay_disponible(self) -> bool:
        """Indica si queda al menos una unidad."""
        return self._cantidad > 0

    def a_diccionario(self) -> dict[str, Any]:
        """Devuelve el stock como diccionario."""
        return {"libro_id": self.libro_id, "cantidad": self.cantidad}

    def __str__(self) -> str:
        """Representación legible del stock."""
        return f"{self.libro.titulo}: {self.cantidad} unidades"


class CotizacionDolar:
    """Registro histórico de la cotización del dólar para un tipo y una fecha."""

    def __init__(
        self,
        tipo: TipoCotizacion,
        fecha: datetime.date,
        compra: float,
        venta: float,
    ) -> None:
        """Crea una cotización. Tipo y fecha la identifican y no pueden cambiar."""
        if not isinstance(tipo, TipoCotizacion):
            raise TypeError("El tipo debe ser un objeto TipoCotizacion.")
        if not isinstance(fecha, datetime.date):
            raise TypeError("La fecha debe ser un objeto datetime.date.")
        self._tipo = tipo
        self._fecha = fecha
        self.actualizar_valores(compra, venta)

    @property
    def tipo(self) -> TipoCotizacion:
        """Tipo de cotización (solo lectura)."""
        return self._tipo

    @property
    def tipo_id(self) -> int:
        """ID del tipo de cotización."""
        return self._tipo.id

    @property
    def fecha(self) -> datetime.date:
        """Fecha de la cotización (solo lectura)."""
        return self._fecha

    @property
    def compra(self) -> float:
        """Valor de compra en pesos."""
        return self._compra

    @property
    def venta(self) -> float:
        """Valor de venta en pesos."""
        return self._venta

    @property
    def promedio(self) -> float:
        """Promedio entre compra y venta."""
        return round((self._compra + self._venta) / 2, 2)

    def actualizar_valores(self, compra: float, venta: float) -> None:
        """Actualiza compra y venta juntos, validando que la venta no sea menor."""
        compra = _validar_monto(compra, "compra")
        venta = _validar_monto(venta, "venta")
        if venta < compra:
            raise ValueError("El valor de venta no puede ser menor al de compra.")
        self._compra = compra
        self._venta = venta

    def a_diccionario(self) -> dict[str, Any]:
        """Devuelve la cotización como diccionario, con la fecha en formato ISO."""
        return {
            "tipo_id": self.tipo_id,
            "fecha": self.fecha.isoformat(),
            "compra": self.compra,
            "venta": self.venta,
        }

    def __str__(self) -> str:
        """Representación legible de la cotización."""
        return (
            f"Dólar {self.tipo.nombre} {self.fecha:%d/%m/%Y}: "
            f"compra $ {self.compra:,.2f} / venta $ {self.venta:,.2f}"
        )
