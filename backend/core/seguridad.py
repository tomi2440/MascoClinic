from passlib.context import CryptContext

# Configuramos bcrypt como nuestro algoritmo de hash
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

def obtener_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def verificar_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)