from sqlalchemy import create_engine, make_url, text
from sqlalchemy.exc import ProgrammingError


def ensure_database(url: str) -> None:
    """Create the PostgreSQL database named in the URL if it does not exist yet."""
    target = make_url(url)
    # CREATE DATABASE needs a connection to some other database, outside a transaction.
    server = create_engine(target.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        with server.connect() as connection:
            exists = connection.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": target.database}
            )
            if not exists:
                quoted = connection.dialect.identifier_preparer.quote(target.database)
                connection.execute(text(f"CREATE DATABASE {quoted}"))
    except ProgrammingError as error:
        raise SystemExit(f"Could not create the database {target.database}: {error.orig}") from None
    finally:
        server.dispose()
