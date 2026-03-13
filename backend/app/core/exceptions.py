from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette import status


class ArchivisionError(Exception):
    def __init__(self, message: str, code: str = "internal_error", http_status: int = status.HTTP_500_INTERNAL_SERVER_ERROR):
        self.message = message
        self.code = code
        self.http_status = http_status


def setup_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ArchivisionError)
    async def handle_archivision_error(request: Request, exc: ArchivisionError):
        return JSONResponse(
            status_code=exc.http_status,
            content={
                "success": False,
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                },
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception):
        # TODO: brancher un vrai logger ici
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "error": {
                    "code": "unexpected_error",
                    "message": "Une erreur inattendue est survenue. Merci de réessayer.",
                },
            },
        )

