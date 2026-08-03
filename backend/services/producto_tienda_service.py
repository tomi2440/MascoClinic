from backend.repositories.producto_tienda_repo import ProductoTiendaRepo
from backend.schemas.producto_tienda_schema import (
    ProductoTiendaInicial,
    ProductoTiendaActualizar,
)
from backend.models.producto_tienda_model import ProductoTiendaModel
from backend.core.errores import NotFoundError, BadRequestError
from sqlalchemy.ext.asyncio import AsyncSession


class ProductoTiendaService:
    def __init__(self):
        self.repo = ProductoTiendaRepo()

    async def crear_producto(
        self, db: AsyncSession, schema: ProductoTiendaInicial
    ) -> ProductoTiendaModel:
        if schema.precio_producto <= 0:
            raise BadRequestError("El precio del producto debe ser mayor a cero.")
        if schema.stock_producto < 0:
            raise BadRequestError(
                "El stock del producto debe ser un valor no negativo."
            )
        db_producto = ProductoTiendaModel(**schema.model_dump())
        return await self.repo.crear(db, db_producto)

    async def obtener_producto_por_id(
        self, db: AsyncSession, producto_id: int
    ) -> ProductoTiendaModel:
        producto = await self.repo.obtener_por_id(db, producto_id)
        if not producto:
            raise NotFoundError("Producto")
        return producto

    async def obtener_todos_los_productos(
        self, db: AsyncSession
    ) -> list[ProductoTiendaModel]:
        productos = await self.repo.obtener_todos(db)
        if not productos:
            raise NotFoundError("Productos")
        return productos

    async def obtener_productos_disponibles(
        self, db: AsyncSession
    ) -> list[ProductoTiendaModel]:
        productos_disponibles = await self.repo.obtener_productos_disponibles(db)
        return productos_disponibles

    async def actualizar_producto(
        self, db: AsyncSession, producto_id: int, schema: ProductoTiendaActualizar
    ) -> ProductoTiendaModel:
        producto = await self.repo.obtener_por_id(db, producto_id)
        if not producto:
            raise NotFoundError("Producto")
        return await self.repo.actualizar(
            db, producto_id, schema.model_dump(exclude_unset=True)
        )

    async def desactivar_producto(
        self, db: AsyncSession, producto_id: int
    ) -> ProductoTiendaModel:
        producto = await self.repo.obtener_por_id(db, producto_id)
        if not producto:
            raise NotFoundError("Producto")
        return await self.repo.desactivar_producto(db, producto_id)

    async def activar_producto(
        self, db: AsyncSession, producto_id: int
    ) -> ProductoTiendaModel:
        producto = await self.repo.obtener_por_id(db, producto_id)
        if not producto:
            raise NotFoundError("Producto")
        return await self.repo.activar_producto(db, producto_id)
