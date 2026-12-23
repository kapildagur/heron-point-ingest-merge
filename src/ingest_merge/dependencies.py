"""FastAPI dependency providers: the one place where services are wired to their adapters."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated

from fastapi import Depends, Request

from ingest_merge.db.repositories import SqlAlchemyMemberReader, SqlAlchemyUnitOfWork
from ingest_merge.domain.deadline_service import DeadlineService
from ingest_merge.domain.ingest_service import IngestService
from ingest_merge.domain.member_service import MemberService

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

    from ingest_merge.config import Settings
    from ingest_merge.domain.nicknames import NicknameDirectory

__all__ = [
    "DeadlineServiceDep",
    "EngineDep",
    "IngestServiceDep",
    "MemberServiceDep",
    "NicknamesDep",
    "SessionFactoryDep",
    "SettingsDep",
    "get_deadline_service",
    "get_engine",
    "get_ingest_service",
    "get_member_service",
    "get_nicknames",
    "get_session_factory",
    "get_settings",
]


def get_settings(request: Request) -> Settings:
    """Return the settings the app was built with."""
    settings: Settings = request.app.state.settings
    return settings


def get_nicknames(request: Request) -> NicknameDirectory:
    """Return the nickname directory loaded at start-up."""
    names: NicknameDirectory = request.app.state.nicknames
    return names


def get_engine(request: Request) -> AsyncEngine:
    """Return the engine created at start-up."""
    engine: AsyncEngine = request.app.state.engine
    return engine


def get_session_factory(request: Request) -> async_sessionmaker[AsyncSession]:
    """Return the factory that opens one session per unit of work."""
    sessions: async_sessionmaker[AsyncSession] = request.app.state.sessions
    return sessions


SettingsDep = Annotated["Settings", Depends(get_settings)]
NicknamesDep = Annotated["NicknameDirectory", Depends(get_nicknames)]
EngineDep = Annotated["AsyncEngine", Depends(get_engine)]
SessionFactoryDep = Annotated["async_sessionmaker[AsyncSession]", Depends(get_session_factory)]


def get_ingest_service(sessions: SessionFactoryDep, names: NicknamesDep) -> IngestService:
    """Build the ingest use case over the SQLAlchemy unit of work."""
    return IngestService(SqlAlchemyUnitOfWork(sessions), names)


def get_member_service(sessions: SessionFactoryDep, settings: SettingsDep) -> MemberService:
    """Build the member use case with the configured ranking weights."""
    return MemberService(SqlAlchemyMemberReader(sessions), settings.ranking_weights())


def get_deadline_service(sessions: SessionFactoryDep) -> DeadlineService:
    """Build the deadline loading use case over the SQLAlchemy unit of work."""
    return DeadlineService(SqlAlchemyUnitOfWork(sessions))


DeadlineServiceDep = Annotated[DeadlineService, Depends(get_deadline_service)]
IngestServiceDep = Annotated[IngestService, Depends(get_ingest_service)]
MemberServiceDep = Annotated[MemberService, Depends(get_member_service)]
