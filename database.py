#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Database Configuration
SQLAlchemy setup for PostgreSQL/SQLite
"""

from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, JSON, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

# Database URL from environment
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./neirotunes.db")

# SQLAlchemy setup
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ============================================================================
# Database Models
# ============================================================================

class User(Base):
    """User model"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String)
    tier = Column(String, default="free")  # free, pro, studio
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Track(Base):
    """Track analysis model"""
    __tablename__ = "tracks"

    id = Column(Integer, primary_key=True, index=True)
    track_id = Column(String, unique=True, index=True, nullable=False)
    user_id = Column(Integer, nullable=True)  # Link to user (optional for now)

    # File info
    filename = Column(String)
    filepath = Column(String)
    file_format = Column(String)
    file_size_mb = Column(Float)

    # Audio analysis
    duration_sec = Column(Float)
    tempo_bpm = Column(Float)
    genre_hint = Column(String)
    burning_man_score = Column(Float)
    burning_man_ready = Column(Boolean)

    # Full analysis JSON
    analysis_data = Column(JSON)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    analyzed_at = Column(DateTime)


# ============================================================================
# Database Initialization
# ============================================================================

def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)
    print("✅ Database tables created successfully")


def get_db():
    """Dependency for getting database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Run initialization if executed directly
if __name__ == "__main__":
    init_db()
    print("Database initialized!")
