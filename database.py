"""
Database connection and session management
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.pool import QueuePool
import logging

from config import (
    DATABASE_URL, 
    DB_POOL_SIZE, 
    DB_MAX_OVERFLOW, 
    DB_POOL_TIMEOUT,
    DB_POOL_RECYCLE
)
from models import Base

logger = logging.getLogger(__name__)


class Database:
    """Database connection manager"""
    
    def __init__(self):
        """Initialize database engine and session factory"""
        self.engine = None
        self.SessionFactory = None
        self._initialize_engine()
        
    def _initialize_engine(self):
        """Create SQLAlchemy engine with connection pooling"""
        try:
            self.engine = create_engine(
                DATABASE_URL,
                poolclass=QueuePool,
                pool_size=DB_POOL_SIZE,
                max_overflow=DB_MAX_OVERFLOW,
                pool_timeout=DB_POOL_TIMEOUT,
                pool_recycle=DB_POOL_RECYCLE,
                echo=False,  # Set to True for SQL query logging
                future=True
            )
            
            # Create session factory
            self.SessionFactory = scoped_session(
                sessionmaker(
                    bind=self.engine,
                    autocommit=False,
                    autoflush=False
                )
            )
            
            logger.info("Database engine initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize database engine: {e}")
            raise
    
    def create_tables(self):
        """Create all tables defined in models"""
        try:
            Base.metadata.create_all(self.engine)
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Failed to create database tables: {e}")
            raise
    
    def drop_tables(self):
        """Drop all tables (use with caution!)"""
        try:
            Base.metadata.drop_all(self.engine)
            logger.warning("All database tables dropped")
        except Exception as e:
            logger.error(f"Failed to drop database tables: {e}")
            raise
    
    def get_session(self):
        """Get a new database session"""
        return self.SessionFactory()
    
    def close_session(self):
        """Close the scoped session"""
        self.SessionFactory.remove()
    
    def dispose(self):
        """Dispose of the connection pool"""
        if self.engine:
            self.engine.dispose()
            logger.info("Database connection pool disposed")


# Global database instance
db = Database()


def get_db_session():
    """
    Utility function to get a database session
    Usage:
        session = get_db_session()
        try:
            # use session
            session.commit()
        except:
            session.rollback()
            raise
        finally:
            session.close()
    """
    return db.get_session()


def init_database():
    """Initialize database and create tables"""
    logger.info("Initializing database...")
    db.create_tables()
    logger.info("Database initialization complete")


if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    
    # Test database connection and create tables
    print("Testing database connection...")
    try:
        init_database()
        print("✓ Database connection successful")
        print("✓ Tables created")
        
        # Test session creation
        session = get_db_session()
        session.close()
        print("✓ Session creation successful")
        
    except Exception as e:
        print(f"✗ Database setup failed: {e}")
        print("\nPlease ensure:")
        print("1. MySQL server is running")
        print("2. Database credentials in config.py are correct")
        print("3. Database 'sec_financial_insights' exists")
        print("\nYou can create the database with:")
        print("  mysql -u root -p -e 'CREATE DATABASE sec_financial_insights CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;'")
