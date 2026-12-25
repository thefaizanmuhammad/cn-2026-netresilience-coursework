"""Keep the socket peer intact for the networking lab."""

from uvicorn_worker import UvicornWorker


class LabWorker(UvicornWorker):
    CONFIG_KWARGS = {**UvicornWorker.CONFIG_KWARGS, "proxy_headers": False}
