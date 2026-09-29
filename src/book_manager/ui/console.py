"""Interfaz interactiva de consola para administrar el catalogo."""

import datetime
from typing import Callable, Iterable, List, Tuple, TypeVar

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
from book_manager.services.services import (
	ServicioCotizacionDolar,
	ServicioCRUD,
	ServicioEditorial,
	ServicioGenero,
	ServicioLibro,
	ServicioMoneda,
	ServicioPrecio,
	ServicioStock,
	ServicioTipoCotizacion,
)

EntidadT = TypeVar("EntidadT", bound=EntidadBase)


def _siguiente_id(servicio: ServicioCRUD[EntidadT]) -> int:
	"""Calcula un ID nuevo a partir de los registros existentes."""
	return max((entidad.id for entidad in servicio.leer_todos()), default=0) + 1


class Consola:
	"""Presenta menus CRUD y delega las operaciones a los servicios."""

	def __init__(
		self,
		servicio_genero: ServicioGenero,
		servicio_editorial: ServicioEditorial,
		servicio_moneda: ServicioMoneda,
		servicio_tipo_cotizacion: ServicioTipoCotizacion,
		servicio_libro: ServicioLibro,
		servicio_precio: ServicioPrecio,
		servicio_stock: ServicioStock,
		servicio_cotizacion: ServicioCotizacionDolar,
	) -> None:
		"""Recibe los servicios que necesita la interfaz."""
		self._generos = servicio_genero
		self._editoriales = servicio_editorial
		self._monedas = servicio_moneda
		self._tipos_cotizacion = servicio_tipo_cotizacion
		self._libros = servicio_libro
		self._precios = servicio_precio
		self._stocks = servicio_stock
		self._cotizaciones = servicio_cotizacion
		self._opciones: List[Tuple[str, Callable[[], None]]] = [
			(
				"Generos",
				lambda: self._menu_crud_por_id(
					"Generos", self._generos, self._nuevo_genero, self._editar_genero
				),
			),
			(
				"Editoriales",
				lambda: self._menu_crud_por_id(
					"Editoriales",
					self._editoriales,
					self._nueva_editorial,
					self._editar_editorial,
				),
			),
			(
				"Monedas",
				lambda: self._menu_crud_por_id(
					"Monedas", self._monedas, self._nueva_moneda, self._editar_moneda
				),
			),
			(
				"Tipos de cotizacion",
				lambda: self._menu_crud_por_id(
					"Tipos de cotizacion",
					self._tipos_cotizacion,
					self._nuevo_tipo_cotizacion,
					self._editar_tipo_cotizacion,
				),
			),
			(
				"Libros",
				lambda: self._menu_crud_por_id(
					"Libros", self._libros, self._nuevo_libro, self._editar_libro
				),
			),
			(
				"Precios",
				lambda: self._menu_crud_por_id(
					"Precios", self._precios, self._nuevo_precio, self._editar_precio
				),
			),
			("Stock", self._menu_stock),
			("Cotizaciones del dolar", self._menu_cotizaciones),
		]

	def ejecutar(self) -> None:
		"""Ejecuta el menu principal hasta que el usuario salga."""
		while True:
			print("\n=== BOOK MANAGER ===")
			for numero, (nombre, _) in enumerate(self._opciones, start=1):
				print(f"{numero}. {nombre}")
			print("0. Salir")

			opcion = self._pedir_entero("Selecciona una opcion: ")
			if opcion == 0:
				print("Fin del programa.")
				return
			if not 1 <= opcion <= len(self._opciones):
				print("Opcion fuera de rango.")
				continue
			self._ejecutar_accion(self._opciones[opcion - 1][1])

	def _menu_crud_por_id(
		self,
		nombre: str,
		servicio: ServicioCRUD[EntidadT],
		crear_entidad: Callable[[int], EntidadT],
		editar_entidad: Callable[[EntidadT], EntidadT],
	) -> None:
		"""Muestra las cuatro operaciones CRUD para entidades con ID."""
		while True:
			opcion = self._mostrar_menu_crud(nombre)
			if opcion == 0:
				return
			acciones: dict[int, Callable[[], None]] = {
				1: lambda: self._mostrar_registros(servicio.leer_todos()),
				2: lambda: self._crear_entidad(servicio, crear_entidad),
				3: lambda: self._actualizar_entidad(
					servicio, nombre, editar_entidad
				),
				4: lambda: self._eliminar_entidad(servicio, nombre),
			}
			accion = acciones.get(opcion)
			if accion is None:
				print("Opcion fuera de rango.")
				continue
			self._ejecutar_accion(accion)

	def _mostrar_menu_crud(self, nombre: str) -> int:
		"""Imprime las opciones CRUD comunes y devuelve la seleccion."""
		print(f"\n--- {nombre} ---")
		print("1. Listar")
		print("2. Crear")
		print("3. Modificar")
		print("4. Eliminar")
		print("0. Volver")
		return self._pedir_entero("Selecciona una opcion: ")

	def _crear_entidad(
		self,
		servicio: ServicioCRUD[EntidadT],
		crear_entidad: Callable[[int], EntidadT],
	) -> None:
		entidad = crear_entidad(_siguiente_id(servicio))
		servicio.crear(entidad)
		print("Registro creado.")

	def _actualizar_entidad(
		self,
		servicio: ServicioCRUD[EntidadT],
		nombre: str,
		editar_entidad: Callable[[EntidadT], EntidadT],
	) -> None:
		entidad = self._seleccionar_entidad(servicio, nombre)
		servicio.actualizar(editar_entidad(entidad))
		print("Registro actualizado.")

	def _eliminar_entidad(
		self, servicio: ServicioCRUD[EntidadT], nombre: str
	) -> None:
		entidad = self._seleccionar_entidad(servicio, nombre)
		if servicio.eliminar(entidad.id):
			print("Registro eliminado.")
		else:
			print("No se encontro el registro.")

	def _seleccionar_entidad(
		self, servicio: ServicioCRUD[EntidadT], nombre: str
	) -> EntidadT:
		entidades = servicio.leer_todos()
		if not entidades:
			raise ValueError(f"No hay registros de {nombre}.")
		self._mostrar_registros(entidades)
		entidad_id = self._pedir_entero("ID: ")
		entidad = servicio.leer_por_id(entidad_id)
		if entidad is None:
			raise ValueError(f"No existe {nombre} con ID {entidad_id}.")
		return entidad

	def _menu_stock(self) -> None:
		"""Administra el stock usando el ID del libro como clave."""
		while True:
			opcion = self._mostrar_menu_crud("Stock")
			if opcion == 0:
				return
			acciones = {
				1: self._listar_stocks,
				2: self._crear_stock,
				3: self._actualizar_stock,
				4: self._eliminar_stock,
			}
			accion = acciones.get(opcion)
			if accion is None:
				print("Opcion fuera de rango.")
				continue
			self._ejecutar_accion(accion)

	def _stocks_existentes(self) -> List[Stock]:
		"""Lista los registros de stock asociados a los libros existentes."""
		stocks = []
		for libro in self._libros.leer_todos():
			stock = self._stocks.leer_por_libro(libro.id)
			if stock is not None:
				stocks.append(stock)
		return stocks

	def _listar_stocks(self) -> None:
		self._mostrar_registros(self._stocks_existentes())

	def _seleccionar_libro(self) -> Libro:
		return self._seleccionar_entidad(self._libros, "libros")

	def _crear_stock(self) -> None:
		libro = self._seleccionar_libro()
		cantidad = self._pedir_entero("Cantidad inicial: ")
		self._stocks.crear(Stock(libro, cantidad))
		print("Stock creado.")

	def _seleccionar_stock(self) -> Stock:
		stocks = self._stocks_existentes()
		if not stocks:
			raise ValueError("No hay registros de stock.")
		self._mostrar_registros(stocks)
		libro_id = self._pedir_entero("ID del libro: ")
		stock = self._stocks.leer_por_libro(libro_id)
		if stock is None:
			raise ValueError(f"No hay stock para el libro con ID {libro_id}.")
		return stock

	def _actualizar_stock(self) -> None:
		stock = self._seleccionar_stock()
		cantidad = self._pedir_entero("Nueva cantidad: ")
		self._stocks.actualizar(Stock(stock.libro, cantidad))
		print("Stock actualizado.")

	def _eliminar_stock(self) -> None:
		stock = self._seleccionar_stock()
		if self._stocks.eliminar(stock.libro_id):
			print("Stock eliminado.")
		else:
			print("No se encontro el registro de stock.")

	def _menu_cotizaciones(self) -> None:
		"""Administra cotizaciones con clave compuesta tipo y fecha."""
		while True:
			opcion = self._mostrar_menu_crud("Cotizaciones del dolar")
			if opcion == 0:
				return
			acciones = {
				1: self._listar_cotizaciones,
				2: self._crear_cotizacion,
				3: self._actualizar_cotizacion,
				4: self._eliminar_cotizacion,
			}
			accion = acciones.get(opcion)
			if accion is None:
				print("Opcion fuera de rango.")
				continue
			self._ejecutar_accion(accion)

	def _cotizaciones_existentes(self) -> List[CotizacionDolar]:
		cotizaciones = []
		for tipo in self._tipos_cotizacion.leer_todos():
			cotizaciones.extend(
				self._cotizaciones.leer_historico_por_tipo(tipo.id)
			)
		return cotizaciones

	def _listar_cotizaciones(self) -> None:
		self._mostrar_registros(self._cotizaciones_existentes())

	def _seleccionar_cotizacion(self) -> CotizacionDolar:
		tipo = self._seleccionar_entidad(self._tipos_cotizacion, "tipos de cotizacion")
		fecha = self._pedir_fecha("Fecha (AAAA-MM-DD): ")
		cotizacion = self._cotizaciones.leer_por_tipo_y_fecha(tipo.id, fecha)
		if cotizacion is None:
			raise ValueError("No existe una cotizacion para ese tipo y fecha.")
		return cotizacion

	def _crear_cotizacion(self) -> None:
		tipo = self._seleccionar_entidad(self._tipos_cotizacion, "tipos de cotizacion")
		fecha = self._pedir_fecha("Fecha (AAAA-MM-DD): ")
		compra = self._pedir_decimal("Valor de compra: ")
		venta = self._pedir_decimal("Valor de venta: ")
		self._cotizaciones.crear(CotizacionDolar(tipo, fecha, compra, venta))
		print("Cotizacion creada.")

	def _actualizar_cotizacion(self) -> None:
		cotizacion = self._seleccionar_cotizacion()
		compra = self._pedir_decimal("Nuevo valor de compra: ")
		venta = self._pedir_decimal("Nuevo valor de venta: ")
		self._cotizaciones.actualizar_valores(
			cotizacion.tipo_id, cotizacion.fecha, compra, venta
		)
		print("Cotizacion actualizada.")

	def _eliminar_cotizacion(self) -> None:
		cotizacion = self._seleccionar_cotizacion()
		if self._cotizaciones.eliminar(cotizacion.tipo_id, cotizacion.fecha):
			print("Cotizacion eliminada.")
		else:
			print("No se encontro la cotizacion.")

	def _nuevo_genero(self, entidad_id: int) -> Genero:
		nombre = self._pedir_texto("Nombre: ")
		descripcion = self._pedir_texto("Descripcion (opcional): ", permitir_vacio=True)
		return Genero(entidad_id, nombre, descripcion)

	def _editar_genero(self, genero: Genero) -> Genero:
		return self._nuevo_genero(genero.id)

	def _nueva_editorial(self, entidad_id: int) -> Editorial:
		nombre = self._pedir_texto("Nombre: ")
		pais = self._pedir_texto("Pais: ")
		contacto = self._pedir_texto("Contacto (opcional): ", permitir_vacio=True)
		return Editorial(entidad_id, nombre, pais, contacto)

	def _editar_editorial(self, editorial: Editorial) -> Editorial:
		return self._nueva_editorial(editorial.id)

	def _nueva_moneda(self, entidad_id: int) -> Moneda:
		codigo = self._pedir_texto("Codigo ISO de tres letras: ")
		nombre = self._pedir_texto("Nombre: ")
		simbolo = self._pedir_texto("Simbolo: ")
		return Moneda(entidad_id, codigo, nombre, simbolo)

	def _editar_moneda(self, moneda: Moneda) -> Moneda:
		return self._nueva_moneda(moneda.id)

	def _nuevo_tipo_cotizacion(self, entidad_id: int) -> TipoCotizacion:
		nombre = self._pedir_texto("Nombre: ")
		descripcion = self._pedir_texto("Descripcion (opcional): ", permitir_vacio=True)
		return TipoCotizacion(entidad_id, nombre, descripcion)

	def _editar_tipo_cotizacion(self, tipo: TipoCotizacion) -> TipoCotizacion:
		return self._nuevo_tipo_cotizacion(tipo.id)

	def _nuevo_libro(self, entidad_id: int) -> Libro:
		isbn = self._pedir_texto("ISBN: ")
		titulo = self._pedir_texto("Titulo: ")
		autor = self._pedir_texto("Autor: ")
		anio = self._pedir_entero("Anio de publicacion: ")
		editorial = self._seleccionar_entidad(self._editoriales, "editoriales")
		genero = self._seleccionar_entidad(self._generos, "generos")
		return Libro(entidad_id, isbn, titulo, autor, anio, editorial, genero)

	def _editar_libro(self, libro: Libro) -> Libro:
		return self._nuevo_libro(libro.id)

	def _nuevo_precio(self, entidad_id: int) -> Precio:
		libro = self._seleccionar_entidad(self._libros, "libros")
		moneda = self._seleccionar_entidad(self._monedas, "monedas")
		monto = self._pedir_decimal("Monto: ")
		return Precio(entidad_id, libro, moneda, monto)

	def _editar_precio(self, precio: Precio) -> Precio:
		return self._nuevo_precio(precio.id)

	@staticmethod
	def _mostrar_registros(registros: Iterable[object]) -> None:
		registros = list(registros)
		if not registros:
			print("No hay registros.")
			return
		for registro in registros:
			print(f"- {registro}")

	@staticmethod
	def _pedir_texto(mensaje: str, permitir_vacio: bool = False) -> str:
		valor = input(mensaje).strip()
		if not valor and not permitir_vacio:
			raise ValueError("El valor no puede estar vacio.")
		return valor

	@staticmethod
	def _pedir_entero(mensaje: str) -> int:
		while True:
			valor = input(mensaje).strip()
			try:
				return int(valor)
			except ValueError:
				print("Ingresa un numero entero valido.")

	@staticmethod
	def _pedir_decimal(mensaje: str) -> float:
		valor = input(mensaje).strip().replace(",", ".")
		try:
			return float(valor)
		except ValueError as error:
			raise ValueError("Ingresa un monto numerico valido.") from error

	@staticmethod
	def _pedir_fecha(mensaje: str) -> datetime.date:
		valor = input(mensaje).strip()
		try:
			return datetime.date.fromisoformat(valor)
		except ValueError as error:
			raise ValueError("Usa el formato de fecha AAAA-MM-DD.") from error

	@staticmethod
	def _ejecutar_accion(accion: Callable[[], None]) -> None:
		try:
			accion()
		except (TypeError, ValueError) as error:
			print(f"Operacion no realizada: {error}")
