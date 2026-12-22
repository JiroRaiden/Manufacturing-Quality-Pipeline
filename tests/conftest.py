import os
import uuid

import psycopg
import pytest
from psycopg import sql

from quality_pipeline.config import connection_args
from quality_pipeline.load import create_tables


@pytest.fixture
def conn():
    """A connection to a throwaway database, so tests never touch the real warehouse."""
    if "WAREHOUSE_HOST" not in os.environ:
        pytest.skip("needs the Postgres container")
    name = f"test_{uuid.uuid4().hex[:12]}"
    args = connection_args()
    with psycopg.connect(**args, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            with psycopg.connect(**{**args, "dbname": name}, autocommit=True) as connection:
                create_tables(connection)
                yield connection
        finally:
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
