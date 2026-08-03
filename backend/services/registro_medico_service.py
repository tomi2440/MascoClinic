from backend.repositories.registro_medico_repo import RegistroMedicoRepo
from backend.repositories.cita_repo import CitaRepo
from backend.models.registro_medico_model import RegistroMedicoModel
from backend.schemas.registro_medico_schema import RegistroMedicoInicial, RegistroMedicoActualizar
from sqlalchemy.ext.asyncio import AsyncSession
from backend.core.errores import NotFoundError, ConflictError

class RegistroMedicoService:
    def __init__(self):
        self.repo = RegistroMedicoRepo()
        self.cita_repo = CitaRepo()

    async def crear_registro(self, db: AsyncSession, schema: RegistroMedicoInicial) -> RegistroMedicoModel:
        cita = await self.cita_repo.obtener_por_id(db, schema.id_cita)
        if not cita:
            raise NotFoundError("Cita")
        registro_existente = await self.repo.obtener_por_cita(db, schema.id_cita)
        if registro_existente:
            raise ConflictError("Esta cita ya tiene un registro médico asociado.")
        db_registro = RegistroMedicoModel(**schema.model_dump())
        return await self.repo.crear(db, db_registro)

    async def obtener_registro_por_cita(self, db: AsyncSession, id_cita: int) -> RegistroMedicoModel:
        registro = await self.repo.obtener_por_cita(db, id_cita)
        if not registro:
            raise NotFoundError("Registro médico")
        return registro

    async def actualizar_registro(self, db: AsyncSession, id_registro: int, schema: RegistroMedicoActualizar) -> RegistroMedicoModel:
        registro = await self.repo.obtener_por_id(db, id_registro)
        if not registro:
            raise NotFoundError("Registro médico")
            
        return await self.repo.actualizar(db, id_registro, schema.model_dump(exclude_unset=True))