"""MySQL connection pool and transaction management."""

from contextlib import contextmanager
from typing import Any, Iterator
import mysql.connector
from mysql.connector import Error as MySQLError, pooling
from utils.config import DatabaseConfig


class DatabaseError(Exception):
    """Raised when a database connection or query operation fails."""


class DatabaseManager:
    """Manages a MySQL connection pool and safe transactional execution."""

    def __init__(self, config: DatabaseConfig, pool_size: int = 5) -> None:
        self._config = config
        self._pool: pooling.MySQLConnectionPool | None = None
        self._pool_size = pool_size

    def _get_pool(self) -> pooling.MySQLConnectionPool:
        """Lazily initialize the MySQL connection pool."""
        if self._pool is None:
            try:
                self._pool = pooling.MySQLConnectionPool(
                    pool_name="inventory_pool",
                    pool_size=self._pool_size,
                    pool_reset_session=True,
                    host=self._config.host,
                    port=self._config.port,
                    database=self._config.database,
                    user=self._config.user,
                    password=self._config.password,
                    autocommit=False,
                    charset="utf8mb4",
                    use_unicode=True,
                )
            except MySQLError as exc:
                raise DatabaseError(
                    f"Could not connect to MySQL at {self._config.host}:{self._config.port} "
                    f"({self._config.database}): {exc}"
                ) from exc
        return self._pool

    def test_connection(self) -> None:
        """Verify database connectivity at startup."""
        with self.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()

    @contextmanager
    def cursor(self, dictionary: bool = True) -> Iterator[Any]:
        """Yield a cursor for read-only or single-statement queries."""
        conn = None
        cur = None
        try:
            conn = self._get_pool().get_connection()
            cur = conn.cursor(dictionary=dictionary)
            yield cur
            conn.commit()
        except MySQLError as exc:
            if conn is not None:
                try:
                    conn.rollback()
                except MySQLError:
                    pass
            raise DatabaseError(self._format_mysql_error(exc)) from exc
        finally:
            if cur is not None:
                cur.close()
            if conn is not None:
                conn.close()

    @contextmanager
    def transaction(self, dictionary: bool = True) -> Iterator[Any]:
        """Yield a cursor inside an explicit transaction with automatic rollback on error."""
        conn = None
        cur = None
        try:
            conn = self._get_pool().get_connection()
            conn.start_transaction()
            cur = conn.cursor(dictionary=dictionary)
            yield cur
            conn.commit()
        except MySQLError as exc:
            if conn is not None:
                try:
                    conn.rollback()
                except MySQLError:
                    pass
            raise DatabaseError(self._format_mysql_error(exc)) from exc
        except Exception:
            if conn is not None:
                try:
                    conn.rollback()
                except MySQLError:
                    pass
            raise
        finally:
            if cur is not None:
                cur.close()
            if conn is not None:
                conn.close()

    def fetch_all(self, query: str, params: tuple | dict | None = None) -> list[dict]:
        """Execute a SELECT query and return all rows as dictionaries."""
        with self.cursor(dictionary=True) as cur:
            cur.execute(query, params or ())
            return list(cur.fetchall())

    def fetch_one(self, query: str, params: tuple | dict | None = None) -> dict | None:
        """Execute a SELECT query and return a single row or None."""
        with self.cursor(dictionary=True) as cur:
            cur.execute(query, params or ())
            return cur.fetchone()

    def execute(self, query: str, params: tuple | dict | None = None) -> int:
        """Execute an INSERT/UPDATE/DELETE statement and return lastrowid or rowcount."""
        with self.cursor(dictionary=True) as cur:
            cur.execute(query, params or ())
            return cur.lastrowid if cur.lastrowid else cur.rowcount

    @staticmethod
    def _format_mysql_error(exc: MySQLError) -> str:
        """Translate common MySQL error codes into readable messages."""
        errno = getattr(exc, "errno", None)
        if errno == 1062:
            return f"Duplicate entry: {exc.msg}"
        if errno == 1451:
            return "Cannot delete this record because it is referenced by existing transactions."
        if errno == 1452:
            return "Referenced parent record does not exist."
        if errno == 1045:
            return "MySQL authentication failed. Check DB_USER and DB_PASSWORD in .env."
        if errno == 1049:
            return "Database 'inventory_system' does not exist. Run database.sql first."
        if errno == 2003:
            return "Cannot reach MySQL Server. Ensure MySQL service is running."
        return str(exc)
