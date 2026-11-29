"""FastAPI application entry point."""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.routes import router


class UTF8JSONResponse(JSONResponse):
    media_type = "application/json; charset=utf-8"


def _is_v1_api(request: Request) -> bool:
    path = request.url.path
    return path == "/api/v1" or path.startswith("/api/v1/")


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
        # Cover successful and handled error responses uniformly. The outer
        # server-error handler covers unhandled failures before response start.
        # Neither policy is authorization or a reverse-proxy cache guarantee.
        response = await call_next(request)
        if _is_v1_api(request):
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

    @app.exception_handler(Exception)
    async def unexpected_error_handler(request: Request, exc: Exception):
        # Starlette's ServerErrorMiddleware sends this response for failures
        # before response start and re-raises for normal server diagnostics.
        # Do not serialize exception text, query parameters or stored records.
        if _is_v1_api(request):
            return UTF8JSONResponse(
                status_code=500,
                content={"error": {"code": "HTTP_ERROR", "message": "Internal server error"}},
                headers={"Cache-Control": "no-store"},
            )
        return PlainTextResponse("Internal Server Error", status_code=500)

    return app


app = create_app()
