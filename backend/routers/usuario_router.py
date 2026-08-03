from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from backend.database import get_db 
from backend.services.usuario_service import UsuarioService
from backend.schemas.usuario_schema import UsuarioCrear, UsuarioActualizar, UsuarioSalida
router = APIRouter(prefix="/usuarios", tags=["Usuarios"])
service = UsuarioService()

@router.post("/", response_model=UsuarioSalida, status_code=status.HTTP_201_CREATED)
async def agregar_usuario(schema: UsuarioCrear, db: AsyncSession = Depends(get_db)):
    """
    Registra un nuevo usuario en el sistema (Cliente, Veterinario o Admin).
    """
    nuevo_usuario = await service.crear_usuario(db, schema)
    return nuevo_usuario

@router.get("/{usuario_id}", response_model=UsuarioSalida)
async def mostrar_usuario_por_id(usuario_id: int, db: AsyncSession = Depends(get_db)):
    """
    Busca un usuario específico por su ID.
    """
    usuario = await service.buscar_por_id(db, usuario_id)
    return usuario

@router.get("/email/{email}", response_model=UsuarioSalida)
async def mostrar_usuario_por_email(email: str, db: AsyncSession = Depends(get_db)):
    """
    Busca un usuario específico por su email.
    """
    usuario = await service.buscar_por_email(db, email)
    return usuario

@router.get("/username/{username}", response_model=UsuarioSalida)
async def mostrar_usuario_por_username(username: str, db: AsyncSession = Depends(get_db)):
    """
    Busca un usuario específico por su username.
    """
    usuario = await service.buscar_por_username(db, username)
    return usuario



@router.patch("/{usuario_id}", response_model=UsuarioSalida)
async def actualizar_usuario(usuario_id: int, schema: UsuarioActualizar, db: AsyncSession = Depends(get_db)):
    """
    Actualiza de forma parcial los datos de un usuario.
    """
    return await service.actualizar_usuario(db, usuario_id, schema)

@router.patch("/{usuario_id}/desactivar", response_model=UsuarioSalida)
async def desactivar_usuario(usuario_id: int, db: AsyncSession = Depends(get_db)):
    """
    Realiza un borrado lógico desactivando al usuario.
    """
    return await service.desactivar_usuario(db, usuario_id)

@router.patch("/{usuario_id}/activar", response_model=UsuarioSalida)
async def activar_usuario(usuario_id: int, db: AsyncSession = Depends(get_db)):
    """
    Vuelve a activar un usuario previamente desactivado.
    """
    return await service.activar_usuario(db, usuario_id)