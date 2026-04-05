"""
Database configuration and session management.
Supports SQLite (default) and PostgreSQL/MySQL via DATABASE_URL env var.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# ---- SET YOUR CLOUD DATABASE URL HERE ----
# TiDB Cloud (MySQL compatible)
DATABASE_URL = "mysql+pymysql://3zU2CgszrUnxWs5.root:5ZKRPNSPeUsLQ48Z@gateway01.ap-southeast-1.prod.aws.tidbcloud.com:4000/test"

# TiDB Serverless requires an SSL connection
connect_args = {"ssl": {"ssl_verify_cert": False}} if "mysql" in DATABASE_URL else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency — yields a DB session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
