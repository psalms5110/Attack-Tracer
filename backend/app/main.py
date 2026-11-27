"""FastAPI application entry point."""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.routes import router


class UTF8JSONResponse(JSONResponse):
    media_type = "application/json; charset=utf-8"


def create_app(repositories=None) -> FastAPI:
    app = FastAPI(
        title="Incident Log Analysis API",
        version="0.1.0",
        default_response_class=UTF8JSONResponse,
    )
    app.state.repositories = repositories
    app.include_router(router)

    @app.middleware("http")
    async def prevent_api_caching(request: Request, call_next):
        # Even the local preview carries sensitive operational metadata.
        # Cover successful and handled error responses uniformly. This is
        # not access control and does not govern unhandled server failures
        # or reverse-proxy behavior.
        response = await call_next(request)
        path = request.url.path
        if path == "/api/v1" or path.startswith("/api/v1/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: StarletteHTTPException):
        code = "NOT_FOUND" if exc.status_code == 404 else "HTTP_ERROR"
        message = "Resource not found" if exc.status_code == 404 else str(exc.detail)
        return UTF8JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": code, "message": message}},
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        return UTF8JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Invalid request parameters",
                }
            },
        )

    return app


app = create_app()
