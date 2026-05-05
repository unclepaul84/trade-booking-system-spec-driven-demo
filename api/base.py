"""Shared SQLAlchemy declarative base — imported by both models and alembic env."""
from sqlalchemy.orm import declarative_base

Base = declarative_base()
