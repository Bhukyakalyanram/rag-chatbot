"""
Database engine, session factory, and declarative Base.
All models (Phase 2) import Base from here; Alembic's env.py imports
Base.metadata for autogeneration.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.core.config import settings

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()
