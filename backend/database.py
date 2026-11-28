import os
import secrets
import sys

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base

_MIN_JWT_SECRET_LENGTH = 32
_PLACEHOLDER_SECRETS = {
    "cambiar-esta-clave-secreta-en-env",
    "genera_una_clave_secreta_larga_y_aleatoria_aqui",
    "reemplaza_con_clave_secreta_de_al_menos_32_caracteres",
    "changeme",
    "secret",
}


class Settings(BaseSettings):
    app_env: str = "production"

    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "mascoclinic_db"
    db_user: str = "postgres"
    db_password: str = ""

    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60

    cita_duracion_minutos: int = 30
    cors_origins: str = (
        "http://localhost:5500,http://127.0.0.1:5500,"
        "http://localhost:3000,http://127.0.0.1:3000"
    )

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    @model_validator(mode="after")
    def validar_jwt_secret_key(self) -> "Settings":
        entorno = self.app_env.strip().lower()
        clave = (self.jwt_secret_key or "").strip()

        if entorno in {"test", "testing"}:
            if (
                not clave
                or len(clave) < _MIN_JWT_SECRET_LENGTH
                or clave.lower() in _PLACEHOLDER_SECRETS
            ):
                self.jwt_secret_key = secrets.token_urlsafe(32)
            else:
                self.jwt_secret_key = clave
            return self

        if not clave:
            raise ValueError(
                "JWT_SECRET_KEY es obligatoria y debe configurarse mediante variables de entorno."
            )
        if clave.lower() in _PLACEHOLDER_SECRETS:
            raise ValueError(
                "JWT_SECRET_KEY no puede usar un valor placeholder inseguro."
            )
        if len(clave) < _MIN_JWT_SECRET_LENGTH:
            raise ValueError(
                f"JWT_SECRET_KEY debe tener al menos {_MIN_JWT_SECRET_LENGTH} caracteres."
            )
        self.jwt_secret_key = clave
        return self

    @property
    def database_url(self) -> URL:
        return URL.create(
            drivername="postgresql+asyncpg",
            username=self.db_user,
            password=self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


def _cargar_settings() -> Settings:
    if "pytest" in sys.modules and "APP_ENV" not in os.environ:
        return Settings(app_env="test")
    return Settings()


settings = _cargar_settings()
engine = create_async_engine(settings.database_url)
SessionLocal = async_sessionmaker(
    bind=engine, expire_on_commit=False, class_=AsyncSession
)
Base = declarative_base()


async def get_db():
    async with SessionLocal() as session:
        yield session
