"""Short, read-only PostgreSQL snapshot for multi-statement repository reads."""
from contextlib import contextmanager


@contextmanager
def read_snapshot(engine):
    """Scope isolation to one read; never change engine/write defaults."""
    with engine.connect() as connection:
        connection = connection.execution_options(
            isolation_level="REPEATABLE READ", postgresql_readonly=True
        )
        with connection.begin():
            yield connection
