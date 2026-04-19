from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker


Base = declarative_base()


def build_engine(database_url: str | None = None) -> Engine:
    url = database_url or os.getenv("DATABASE_URL", "sqlite:///./career_app.db")
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, future=True)


class DatabaseManager:
    def __init__(self, database_url: str | None = None) -> None:
        self.engine = build_engine(database_url)
        self.session_local = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine,
            expire_on_commit=False,
            future=True,
        )

    def create_tables(self) -> None:
        Base.metadata.create_all(bind=self.engine)
        self._migrate_sqlite_applications_table()

    @contextmanager
    def session(self) -> Generator[Session, None, None]:
        db = self.session_local()
        try:
            yield db
        finally:
            db.close()

    def _migrate_sqlite_applications_table(self) -> None:
        if self.engine.url.get_backend_name() != "sqlite":
            return

        with self.engine.begin() as connection:
            create_sql = connection.exec_driver_sql(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name='applications'"
            ).scalar()
            if not create_sql or "UNIQUE" not in create_sql.upper():
                return

            connection.exec_driver_sql(
                """
                CREATE TABLE applications_new (
                    id INTEGER NOT NULL PRIMARY KEY,
                    cover_letter TEXT NOT NULL,
                    user_id INTEGER NOT NULL,
                    job_id INTEGER NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users (id),
                    FOREIGN KEY(job_id) REFERENCES jobs (id)
                )
                """
            )
            connection.exec_driver_sql(
                """
                INSERT INTO applications_new (id, cover_letter, user_id, job_id)
                SELECT id, cover_letter, user_id, job_id
                FROM applications
                """
            )
            connection.exec_driver_sql("DROP TABLE applications")
            connection.exec_driver_sql("ALTER TABLE applications_new RENAME TO applications")
            connection.exec_driver_sql(
                "CREATE INDEX IF NOT EXISTS ix_applications_id ON applications (id)"
            )
