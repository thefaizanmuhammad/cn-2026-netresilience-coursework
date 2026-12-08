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
from starlette.exceptions import HTTPException

from .database import database_reachable
from .records import router as records_router

app = FastAPI(title="NetResilience", version="1.0.0")
logger = logging.getLogger(__name__)
server_ip = str(IPv4Address(os.environ["SERVER_IP"]))
app.include_router(records_router, prefix="/api/v1")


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
    location = "local" if client_ip in ("127.0.0.1", server_ip) else "remote"
    return {
        "ok": True,
        "data": {"client_ip": client_ip, "server_ip": server_ip, "location": location},
    }
