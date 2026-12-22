import os
from functools import lru_cache

import psycopg
from azure.identity import ManagedIdentityCredential
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool


@lru_cache
def engine():
    host = os.environ["PGHOST"]
    database = os.environ["PGDATABASE"]
    user = os.environ["PGUSER"]
    ca = os.environ["PGSSLROOTCERT"]
    port = int(os.environ.get("PGPORT", "5432"))
    identity = ManagedIdentityCredential(client_id=os.environ.get("AZURE_CLIENT_ID"))

    def connect():
        token = identity.get_token(
            "https://ossrdbms-aad.database.windows.net/.default"
        ).token
        return psycopg.connect(
            host=host,
            port=port,
            dbname=database,
            user=user,
            password=token,
            sslmode="verify-full",
            sslrootcert=ca,
        )

    return create_engine("postgresql+psycopg://", creator=connect, poolclass=NullPool)


def get_session():
    with Session(engine()) as session:
        with session.begin():
            yield session
