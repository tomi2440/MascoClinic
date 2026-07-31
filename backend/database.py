from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base
from pydantic_settings import BaseSettings, SettingsConfigDict


# Creamos una clase Settings que hereda de BaseSettings para manejar la configuración de la base de datos y JWT.
class Settings(BaseSettings):
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "mascoclinic_db"
    db_user: str = "postgres"
    db_password: str = ""

    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Creamos una propiedad database_url que devuelve la cadena de conexión a la base de datos.
    @property
    def database_url(self) -> str:
        return f"postgresql+asyncpg://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"


# Creamos una instancia de la clase Settings para poder acceder a la configuración de la base de datos y JWT.
settings = Settings()
# Creamos un motor de base de datos asíncrono y una sesión asíncrona para poder interactuar con la base de datos.
engine = create_async_engine(settings.database_url)
SessionLocal = async_sessionmaker(
    bind=engine, expire_on_commit=False, class_=AsyncSession
)
# Creamos una clase Base que hereda de declarative_base para poder crear tablas en la base de datos.
Base = declarative_base()


async def get_db():
    async with SessionLocal() as session:
        yield session
