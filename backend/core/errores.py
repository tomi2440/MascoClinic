from fastapi import HTTPException, status


class NotFoundError(HTTPException):
    def __init__(self, entidad: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{entidad} no encontrado(a) en el sistema.",
        )


class BadRequestError(HTTPException):
    def __init__(self, mensaje: str):
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail=mensaje)


class UnauthorizedError(HTTPException):
    def __init__(self, mensaje: str = "Credenciales inválidas o sesión expirada."):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=mensaje,
            headers={"WWW-Authenticate": "Bearer"},
        )


class ForbiddenError(HTTPException):
    def __init__(
        self, mensaje: str = "No tienes permisos suficientes para realizar esta acción."
    ):
        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=mensaje)


class ConflictError(HTTPException):
    def __init__(self, mensaje: str):
        super().__init__(status_code=status.HTTP_409_CONFLICT, detail=mensaje)
