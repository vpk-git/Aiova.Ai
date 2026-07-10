import os
import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load database URLs
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/hcp_crm")
SQLITE_FALLBACK_URL = os.getenv("SQLITE_FALLBACK_URL", "sqlite:///./hcp_crm.db")

Base = declarative_base()
Engine = None
SessionLocal = None

def initialize_database():
    global Engine, SessionLocal
    # Try PostgreSQL first
    if DATABASE_URL.startswith("postgresql"):
        try:
            logger.info(f"Attempting to connect to PostgreSQL at {DATABASE_URL.split('@')[-1]}...")
            # We add a short timeout for connection testing
            temp_engine = create_engine(
                DATABASE_URL, 
                connect_args={"connect_timeout": 3}
            )
            # Try to connect
            with temp_engine.connect() as conn:
                pass
            logger.info("Successfully connected to PostgreSQL. Using it as primary database.")
            Engine = temp_engine
        except Exception as e:
            logger.warning(
                f"PostgreSQL connection failed: {e}. "
                f"Falling back to local SQLite database: {SQLITE_FALLBACK_URL}"
            )
            Engine = create_engine(
                SQLITE_FALLBACK_URL,
                connect_args={"check_same_thread": False} if SQLITE_FALLBACK_URL.startswith("sqlite") else {}
            )
    else:
        # If not postgresql, use sqlite
        logger.info(f"Using database URL: {DATABASE_URL}")
        Engine = create_engine(
            DATABASE_URL,
            connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
        )

    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=Engine)

# Initialize on module import
initialize_database()

def get_db():
    """Dependency helper to retrieve DB session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
