from fastapi import Request
from fastapi.responses import JSONResponse
from loguru import logger

class PlatformError(Exception):
    """Base exception class for energy platform errors."""
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)

class DatasetNotFoundError(PlatformError):
    def __init__(self, message: str = "Requested dataset file was not found in the workspace."):
        super().__init__(message, 404)

class ModelNotTrainedError(PlatformError):
    def __init__(self, message: str = "The requested machine learning model has not been trained yet."):
        super().__init__(message, 400)

class DatabaseIntegrityError(PlatformError):
    def __init__(self, message: str = "Database operation violated system schema integrity limits."):
        super().__init__(message, 500)

async def platform_exception_handler(request: Request, exc: PlatformError):
    """Global handler for platform exceptions to return unified JSON error responses."""
    logger.error(f"PlatformError [{exc.status_code}]: {exc.message} on URL: {request.url.path}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.message,
            "status_code": exc.status_code,
            "path": request.url.path
        }
    )
