"""Lazy database/repository dependencies; tests can inject repositories."""
from dataclasses import dataclass
from functools import lru_cache

from fastapi import Request
from sqlalchemy.engine import Engine

from app.database import create_database_engine
from app.repositories.postgres import PostgresEventRepository
from app.repositories.result_repository import (
    PostgresDetectionRepository,
    PostgresIncidentRepository,
)
from app.repositories.attack_path_repository import PostgresAttackPathRepository


@dataclass
class ApiRepositories:
    events: object
    detections: object
    incidents: object
    attack_paths: object
    engine: Engine | None = None


@lru_cache(maxsize=1)
def _get_engine() -> Engine:
    # Database environment variables are read only when an API request
    # actually needs the database, not while importing app.main.
    return create_database_engine()


def get_repositories(request: Request) -> ApiRepositories:
    configured = getattr(request.app.state, "repositories", None)
    if configured is not None:
        return configured

    engine = _get_engine()
    return ApiRepositories(
        events=PostgresEventRepository(engine),
        detections=PostgresDetectionRepository(engine),
        incidents=PostgresIncidentRepository(engine),
        attack_paths=PostgresAttackPathRepository(engine),
        engine=engine,
    )
