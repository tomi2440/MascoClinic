from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
from backend.enums import TipoNotificacion


class NotificacionSalida(BaseModel):
    id_notificacion: int = Field(..., description="ID de la notificación")
    id_usuario: int = Field(..., description="ID del usuario destinatario")
    tipo: TipoNotificacion = Field(..., description="Tipo de notificación")
    mensaje: str = Field(..., description="Contenido del mensaje")
    leida: bool = Field(..., description="Indica si ya fue leída")
    fecha_creacion: datetime = Field(..., description="Fecha y hora de creación")

    model_config = ConfigDict(from_attributes=True)
