from backend.repositories.cita_repo import CitaRepo
from backend.repositories.usuario_repo import UsuarioRepo
from backend.repositories.mascota_repo import MascotaRepo
from backend.models.cita_model import CitaModel
from backend.schemas.cita_schema import CitaCrear, CitaActualizar, CitaSalida
from backend.core.errores import NotFoundError, ConflictError
from sqlalchemy.ext.asyncio import AsyncSession
from backend.enums import EstadoCita

class CitaService:
    def __init__(self):
        self.repo = CitaRepo()
        self.usuario_repo = UsuarioRepo()
        self.mascota_repo = MascotaRepo()

    async def crear_cita(self, db: AsyncSession, schema: CitaCrear) -> CitaModel:
        persona = await self.usuario_repo.obtener_por_id(db, schema.id_usuario)
        if not persona:
            raise NotFoundError("Usuario")
        mascota = await self.mascota_repo.obtener_por_id(db, schema.id_mascota)
        if not mascota:
            raise NotFoundError("Mascota")
        veterinario = await self.usuario_repo.obtener_por_id(db, schema.id_veterinario)
        if not veterinario:
            raise NotFoundError("Veterinario")
        # Verificar si ya existe una cita para la misma mascota en la misma fecha y hora
        cita_mascota = await self.repo.obtener_por_mascota_y_fecha(db, schema.id_mascota, schema.fecha_cita)
        if cita_mascota:
            raise ConflictError("Ya existe una cita para esta mascota en la misma fecha y hora.")
        cita_veterinario = await self.repo.obtener_por_veterinario_y_fecha(db, schema.id_veterinario, schema.fecha_cita)
        if cita_veterinario:
            raise ConflictError("El veterinario ya tiene una cita en la misma fecha y hora.")
        db_cita = CitaModel(**schema.model_dump())
        return await self.repo.crear(db, db_cita)

    async def listar_citas_dia(self, db: AsyncSession, fecha: str) -> list[CitaSalida]:
        return await self.repo.obtener_citas_dia(db, fecha)

    async def listar_citas_pendientes(self, db: AsyncSession) -> list[CitaSalida]:
        return await self.repo.obtener_citas_pendientes(db)

    async def listar_citas_por_usuario(self, db: AsyncSession, usuario_id: int) -> list[CitaSalida]:
        return await self.repo.obtener_citas_por_usuario(db, usuario_id)

    async def listar_citas_por_veterinario(self, db: AsyncSession, veterinario_id: int) -> list[CitaSalida]:
        return await self.repo.obtener_citas_por_veterinario(db, veterinario_id)

    async def cancelar_cita(self, db: AsyncSession, id: int) -> CitaModel:
        cita = await self.repo.obtener_por_id(db, id)
        if not cita:
            raise NotFoundError("Cita")
        if cita.estado_cita != EstadoCita.PENDIENTE:
            raise ConflictError("Solo se pueden cancelar citas pendientes.")
        return await self.repo.cancelar_cita(db, id)

    async def confirmar_cita(self, db: AsyncSession, id: int) -> CitaModel:
        cita = await self.repo.obtener_por_id(db, id)
        if not cita:
            raise NotFoundError("Cita")
        if cita.estado_cita != EstadoCita.PENDIENTE:
            raise ConflictError("Solo se pueden confirmar citas pendientes.")
        return await self.repo.confirmar_cita(db, id)

    async def actualizar_cita(self, db: AsyncSession, id: int, schema: CitaActualizar) -> CitaModel:
        cita = await self.repo.obtener_por_id(db, id)
        if not cita:
            raise NotFoundError("Cita")
        if cita.estado_cita != EstadoCita.PENDIENTE:
            raise ConflictError("Solo se pueden actualizar citas pendientes.")
        return await self.repo.actualizar(db, id, schema.model_dump(exclude_unset=True))
    

    