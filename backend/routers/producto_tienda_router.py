from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from backend.database import get_db
from backend.services.producto_tienda_service import ProductoTiendaService
from backend.schemas.producto_tienda_schema import (
    ProductoTiendaInicial,
    ProductoTiendaActualizar,
    ProductoTiendaSalida,
)

router = APIRouter(prefix="/productos", tags=["Productos"])
service = ProductoTiendaService()

@router.post("/", response_model=ProductoTiendaSalida, status_code=status.HTTP_201_CREATED)
async def agregar_producto(schema: ProductoTiendaInicial, db: AsyncSession = Depends(get_db)):
    """
    Registra un nuevo producto en el sistema.
    """
    nuevo_producto = await service.crear_producto(db, schema)
    return nuevo_producto

@router.get("/", response_model=list[ProductoTiendaSalida])
async def listar_productos(db: AsyncSession = Depends(get_db)):
    """
    Lista todos los productos registrados en el sistema.
    """
    productos = await service.obtener_todos_los_productos(db)
    return productos

@router.get("/activos", response_model=list[ProductoTiendaSalida])
async def listar_productos_activos(db: AsyncSession = Depends(get_db)):
    """
    Lista todos los productos activos registrados en el sistema.
    """
    productos = await service.obtener_productos_disponibles(db)
    return productos

@router.get("/{producto_id}", response_model=ProductoTiendaSalida)
async def mostrar_producto_por_id(producto_id: int, db: AsyncSession = Depends(get_db)):
    """
    Muestra un producto por su ID.
    """
    return await service.obtener_producto_por_id(db, producto_id)

@router.patch("/{producto_id}", response_model=ProductoTiendaSalida)
async def actualizar_producto(
    producto_id: int, schema: ProductoTiendaActualizar, db: AsyncSession = Depends(get_db)
):
    """
    Actualiza de forma parcial los datos de un producto.
    """
    return await service.actualizar_producto(db, producto_id, schema)

@router.patch("/{producto_id}/desactivar", response_model=ProductoTiendaSalida)
async def desactivar_producto(producto_id: int, db: AsyncSession = Depends(get_db)):
    """
    Realiza un borrado lógico desactivando a un producto.
    """
    return await service.desactivar_producto(db, producto_id)

@router.patch("/{producto_id}/activar", response_model=ProductoTiendaSalida)
async def activar_producto(producto_id: int, db: AsyncSession = Depends(get_db)):
    """
    Realiza un borrado lógico activando a un producto.
    """
    return await service.activar_producto(db, producto_id)