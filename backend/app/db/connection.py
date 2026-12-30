"""Shared SQLAlchemy engine helpers for local PostgreSQL and Neon.

The project uses pg8000. For remote PostgreSQL hosts, pg8000 TLS must be
configured with an SSLContext passed through SQLAlchemy's connect_args.
"""
from __future__ import annotations

import ssl
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, URL, make_url

_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def normalize_database_url(database_url: str | URL) -> URL:
    """Normalize PostgreSQL URLs for the project's pg8000 driver.

    Neon-provided libpq-style URLs commonly include query parameters such as
    sslmode=require. This project passes TLS as pg8000's ``ssl_context``
    connect argument instead, so URL query parameters are removed here.
    """
    url = make_url(database_url)

    if url.drivername in {"postgres", "postgresql"}:
        url = url.set(drivername="postgresql+pg8000")
    elif url.drivername != "postgresql+pg8000":
        raise ValueError(
            "DATABASE_URL must use PostgreSQL; this backend is configured for pg8000."
        )

    return url.set(query={})


def create_postgres_engine(database_url: str | URL, **engine_options: Any) -> Engine:
    """Create a pg8000 engine, enabling certificate-verified TLS remotely."""
    url = normalize_database_url(database_url)
    connect_args = dict(engine_options.pop("connect_args", {}) or {})

    if url.host and url.host.lower() not in _LOCAL_HOSTS:
        connect_args.setdefault("ssl_context", ssl.create_default_context())

    if connect_args:
        engine_options["connect_args"] = connect_args

    return create_engine(url, **engine_options)
