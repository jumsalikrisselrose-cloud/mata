
import os
from pathlib import Path
from urllib.parse import unquote, urlparse

import pg8000.dbapi
from dotenv import load_dotenv


# ==========================================
# ENVIRONMENT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_FILE, override=False)


def _get_database_url() -> str:
    """Get PostgreSQL connection URL from .env."""

    database_url = os.getenv("DATABASE_URL", "").strip()

    if not database_url:
        raise RuntimeError(
            f"DATABASE_URL is missing. "
            f"Please check your .env file at: {ENV_FILE}"
        )

    return database_url


# ==========================================
# DATABASE CURSOR WRAPPER
# ==========================================

class DictCursorWrapper:

    def __init__(self, cursor):
        self._cursor = cursor

    def execute(self, sql, params=None):
        if params is not None:
            self._cursor.execute(sql, params)
        else:
            self._cursor.execute(sql)

        return self

    def fetchone(self):
        row = self._cursor.fetchone()

        if row is None:
            return None

        columns = [
            column[0]
            for column in self._cursor.description
        ]

        return dict(zip(columns, row))

    def fetchall(self):
        rows = self._cursor.fetchall()

        columns = [
            column[0]
            for column in self._cursor.description
        ]

        return [
            dict(zip(columns, row))
            for row in rows
        ]

    def close(self):
        self._cursor.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self._cursor.close()


# ==========================================
# DATABASE CONNECTION WRAPPER
# ==========================================

class DictConnectionWrapper:

    def __init__(self, conn):
        self._conn = conn

    def cursor(self):
        return DictCursorWrapper(
            self._conn.cursor()
        )

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            if exc_type:
                self._conn.rollback()
            else:
                self._conn.commit()
        finally:
            self._conn.close()


# ==========================================
# CONNECT TO POSTGRESQL
# ==========================================

def _connect_pg8000():

    database_url = _get_database_url()
    parsed = urlparse(database_url)

    if parsed.scheme not in ("postgresql", "postgres"):
        raise RuntimeError(
            "Invalid DATABASE_URL scheme. "
            "Expected postgresql://"
        )

    if not parsed.hostname:
        raise RuntimeError(
            "Invalid DATABASE_URL: missing hostname."
        )

    if not parsed.username:
        raise RuntimeError(
            "Invalid DATABASE_URL: missing username."
        )

    if parsed.password is None:
        raise RuntimeError(
            "Invalid DATABASE_URL: missing password."
        )

    database_name = (
        unquote(parsed.path.lstrip("/"))
        if parsed.path
        else "postgres"
    )

    if not database_name:
        database_name = "postgres"

    try:
        raw_connection = pg8000.dbapi.connect(
            user=unquote(parsed.username),
            password=unquote(parsed.password),
            host=parsed.hostname,
            port=parsed.port or 5432,
            database=database_name,
            ssl_context=True
        )

        return DictConnectionWrapper(raw_connection)

    except Exception as error:
        raise RuntimeError(
            f"PostgreSQL connection failed: {error}"
        ) from error


# ==========================================
# DATABASE DEPENDENCY
# ==========================================

def get_db():

    connection = _connect_pg8000()

    try:
        yield connection

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ==========================================
# INITIALIZE DATABASE TABLES
# ==========================================

def init_db():

    connection = _connect_pg8000()

    try:
        with connection as conn:

            with conn.cursor() as cursor:

                # USERS TABLE
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                        id SERIAL PRIMARY KEY,
                        username TEXT NOT NULL UNIQUE,
                        password_hash TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)

                # PRODUCTS TABLE
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS products (
                        id SERIAL PRIMARY KEY,
                        name TEXT NOT NULL,
                        price DOUBLE PRECISION NOT NULL,
                        stock INTEGER NOT NULL DEFAULT 0,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)

                # ADD IMAGE PATH TO EXISTING PRODUCTS TABLE
                cursor.execute("""
                    ALTER TABLE products
                    ADD COLUMN IF NOT EXISTS image_path TEXT;
                """)

                # SALES TABLE
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS sales (
                        id SERIAL PRIMARY KEY,
                        product_id INTEGER REFERENCES products(id)
                            ON DELETE SET NULL,
                        quantity INTEGER NOT NULL,
                        unit_price DOUBLE PRECISION NOT NULL,
                        total_amount DOUBLE PRECISION NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)

                # EXPENSES TABLE
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS expenses (
                        id SERIAL PRIMARY KEY,
                        title TEXT NOT NULL,
                        amount DOUBLE PRECISION NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)

        print("DATABASE TABLES INITIALIZED SUCCESSFULLY!")

    except Exception as error:
        print(f"DATABASE INITIALIZATION FAILED: {error}")
        raise


# ==========================================
# TEST DATABASE CONNECTION
# ==========================================

def test_connection():

    connection = _connect_pg8000()

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT version();")
            result = cursor.fetchone()

            print("DATABASE CONNECTED SUCCESSFULLY!")
            print("POSTGRESQL VERSION:", result)

    finally:
        connection.close()
