from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from app.core.settings import Settings

CONNECT_TIMEOUT_SECONDS = 2
STATEMENT_TIMEOUT_MS = 2000
POOL_SIZE = 6


def create_database_engine(settings: Settings) -> Engine | None:
    url = settings.db_url()
    if url is None:
        return None
    if settings.app_env == "production":
        url = url.update_query_dict({"sslmode": "verify-full"})
    return create_engine(
        url,
        connect_args={
            "connect_timeout": CONNECT_TIMEOUT_SECONDS,
            "options": f"-c statement_timeout={STATEMENT_TIMEOUT_MS}",
        },
        pool_pre_ping=True,
        pool_timeout=2,
        pool_size=POOL_SIZE,
        max_overflow=0,
        hide_parameters=True,
    )


def check_database(engine: Engine | None) -> bool:
    if engine is None:
        return False
    try:
        with sessionmaker(bind=engine)() as session:
            installed = session.scalar(
                text("SELECT extversion FROM pg_extension WHERE extname='vector'")
            )
            revision = session.scalar(text("SELECT version_num FROM alembic_version"))
            distance = session.scalar(text("SELECT '[1,2]'::vector <-> '[4,6]'::vector"))
            return bool(
                installed
                and revision
                in {
                    "0001_vector",
                    "0002_knowledge",
                    "0003_chat",
                    "0004_chat_requests",
                    "0005_documentary_facts",
                }
                and distance == 5
            )
    except SQLAlchemyError:
        return False
