"""FastAPI entry point for NetResilience."""

import logging
import os
import socket
from ipaddress import IPv4Address

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException

from .auth import COOKIE_NAME, CurrentUser, authenticate, router as auth_router
from .database import database_reachable
from .records import router as records_router

app = FastAPI(title="NetResilience", version="1.0.0")
logger = logging.getLogger(__name__)
server_ip = str(IPv4Address(os.environ["SERVER_IP"]))
app.include_router(records_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")


def error_response(status_code: int, message: str, details=None, headers=None):
    return JSONResponse(
        status_code=status_code,
        content={"ok": False, "error": {"message": message, "details": details}},
        headers=headers,
    )


@app.exception_handler(RequestValidationError)
async def invalid_input(request: Request, error: RequestValidationError):
    details = [
        {"field": issue["loc"], "message": issue["msg"]}
        for issue in error.errors()
    ]
    return error_response(400, "Invalid request.", jsonable_encoder(details))


@app.exception_handler(HTTPException)
async def http_error(request: Request, error: HTTPException):
    return error_response(error.status_code, error.detail, headers=error.headers)


@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, error: SQLAlchemyError):
    logger.error("Database operation failed: %s", type(error).__name__)
    return error_response(500, "Database operation failed.")


@app.middleware("http")
async def authorize(request: Request, call_next):
    path = request.url.path.rstrip("/")
    admin_route = path == "/api/v1/admin" or path.startswith("/api/v1/admin/")
    records_route = path == "/api/v1/records" or path.startswith("/api/v1/records/")
    if admin_route or records_route or path in ("/api/v1/auth/me", "/api/v1/auth/change-password"):
        try:
            user = await run_in_threadpool(authenticate, request.cookies.get(COOKIE_NAME))
        except SQLAlchemyError as error:
            return await database_error(request, error)
        if user is None:
            return error_response(401, "Sign in required.")
        if admin_route and user["role"] != "admin":
            return error_response(403, "Administrator role required.")
        request.state.user = user
    return await call_next(request)


@app.get("/api/v1/admin/status")
def admin_status(user: CurrentUser):
    return {"ok": True, "data": user}


@app.get("/api/v1/health")
def health():
    return {
        "ok": True,
        "data": {
            "hostname": socket.gethostname(),
            "ip": server_ip,
            "database": database_reachable(),
        },
    }


@app.get("/api/v1/whoami")
def whoami(request: Request):
    client_ip = request.client.host if request.client else None
    # Only VM1 supplies proxy metadata. Never use it to authorize requests.
    if client_ip and client_ip == os.getenv("TRUSTED_PROXY_IP"):
        logging.getLogger("uvicorn.error").info(
            "whoami tcp_peer=%s X-Real-IP=%r X-Forwarded-For=%r server=%s",
            client_ip, request.headers.get("x-real-ip", "")[:64],
            request.headers.get("x-forwarded-for", "")[-128:], server_ip,
        )
    location = "local" if client_ip in ("127.0.0.1", server_ip) else "remote"
    return {
        "ok": True,
        "data": {"client_ip": client_ip, "server_ip": server_ip, "location": location},
    }
