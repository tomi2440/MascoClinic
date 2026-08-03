from backend.repositories.mascota_repo import MascotaRepo
from backend.repositories.usuario_repo import UsuarioRepo
from backend.models.mascota_model import MascotaModel
from backend.schemas.mascota_schema import MascotaInicial, MascotaActualizar
from sqlalchemy.ext.asyncio import AsyncSession
from backend.core.errores import NotFoundError

class MascotaService:
    def __init__(self):
        self.repo = MascotaRepo()
        self.usuario_repo = UsuarioRepo()

    async def crear_mascota(self, db: AsyncSession, schema: MascotaInicial) -> MascotaModel:
        persona = await self.usuario_repo.obtener_por_id(db, schema.id_usuario)
        if not persona:
            raise NotFoundError("Usuario")
        db_mascota = MascotaModel(**schema.model_dump())
        return await self.repo.crear(db, db_mascota)

    async def actualizar_mascota(self, db: AsyncSession, id_mascota: int, schema: MascotaActualizar) -> MascotaModel:
        mascota = await self.repo.obtener_por_id(db, id_mascota)
        if not mascota:
            raise NotFoundError(f"La mascota con ID {id_mascota} no existe.")
        return await self.repo.actualizar(db, mascota, schema.model_dump(exclude_unset=True))
    
    async def listar_mascotas_por_usuario(self, db: AsyncSession, usuario_id: int) -> list[MascotaModel]:
        usuario = await self.usuario_repo.obtener_por_id(db, usuario_id)
        if not usuario:
            raise NotFoundError("Usuario")
        return await self.repo.obtener_por_usuario(db, usuario_id)

    async def desactivar_mascota(self, db: AsyncSession, id_mascota: int) -> MascotaModel:
        mascota = await self.repo.obtener_por_id(db, id_mascota)
        if not mascota:
            raise NotFoundError(f"La mascota con ID {id_mascota} no existe.")
        return await self.repo.desactivar_mascota(db, id_mascota)

    async def activar_mascota(self, db: AsyncSession, id_mascota: int) -> MascotaModel:
        mascota = await self.repo.obtener_por_id(db, id_mascota)
        if not mascota:
            raise NotFoundError(f"La mascota con ID {id_mascota} no existe.")
        return await self.repo.activar_mascota(db, id_mascota)
    
