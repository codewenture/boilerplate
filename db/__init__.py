"""Database package — SQLAlchemy async engine, session factory, and declarative base.

All models import Base from db.database.
All routes use get_db() from db.deps.
All schema migrations are managed via Alembic.
"""
