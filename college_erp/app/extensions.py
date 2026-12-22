"""Shared extension instances and high-performance database connection optimizations.

Kept in a dedicated module so that models, blueprints and the application
factory can all import the same ``db`` object without circular imports.
Configures SQLite with production-grade WAL mode, memory caching, and low-latency PRAGMAs.
"""
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine

db = SQLAlchemy()


@event.listens_for(Engine, "connect")
def optimize_sqlite_connection(dbapi_connection, connection_record):
    """Apply high-performance database optimizations for SQLite connections.

    - journal_mode=WAL: Enables concurrent reads while writing, avoiding database locks.
    - synchronous=NORMAL: Drastic write performance boost while maintaining durability in WAL.
    - cache_size=-64000: 64 MB in-memory page cache for lightning queries.
    - busy_timeout=5000: Waits up to 5 seconds during lock contention rather than failing immediately.
    - temp_store=MEMORY: Keeps temporary tables and indices in RAM.
    - mmap_size=268435456: 256 MB memory-mapped I/O for direct kernel page access.
    - foreign_keys=ON: Enforces relational integrity across all 168 tables.
    """
    if type(dbapi_connection).__module__.startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA journal_mode = WAL;")
            cursor.execute("PRAGMA synchronous = NORMAL;")
            cursor.execute("PRAGMA cache_size = -64000;")
            cursor.execute("PRAGMA busy_timeout = 5000;")
            cursor.execute("PRAGMA temp_store = MEMORY;")
            cursor.execute("PRAGMA mmap_size = 268435456;")
            cursor.execute("PRAGMA foreign_keys = ON;")
        finally:
            cursor.close()
