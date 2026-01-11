"""
Configuration settings for SEC Financial Insights Platform
"""

from dotenv import load_dotenv
load_dotenv()

import os
from pathlib import Path

# Project root directory
PROJECT_ROOT = Path(__file__).parent.absolute()

# SEC EDGAR API Configuration
SEC_EDGAR_BASE_URL = "https://data.sec.gov"
SEC_EDGAR_SEARCH_URL = f"{SEC_EDGAR_BASE_URL}/submissions"
SEC_EDGAR_ARCHIVES_URL = "https://www.sec.gov/cgi-bin/browse-edgar"

# SEC requires User-Agent header with contact information
# IMPORTANT: Update this with your actual contact information
SEC_USER_AGENT = "Financial Insights Platform contact@example.com"

# Rate limiting (SEC allows max 10 requests per second)
SEC_RATE_LIMIT_REQUESTS = 10
SEC_RATE_LIMIT_PERIOD = 1.0  # seconds

# Storage paths
DATA_DIR = PROJECT_ROOT / "data"
RAW_FILINGS_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

# Create directories if they don't exist
RAW_FILINGS_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)

# MySQL Database Configuration
# Default values - can be overridden via environment variables
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_NAME = os.getenv("DB_NAME", "sec_financial_insights")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")

# SQLAlchemy connection string
DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"

# Database connection pool settings
DB_POOL_SIZE = 5
DB_MAX_OVERFLOW = 10
DB_POOL_TIMEOUT = 30
DB_POOL_RECYCLE = 3600  # Recycle connections after 1 hour

# Filing types to support
SUPPORTED_FILING_TYPES = ["10-K", "10-Q"]

# Financial statement types
STATEMENT_TYPES = [
    "BALANCE_SHEET",
    "INCOME_STATEMENT", 
    "CASH_FLOW_STATEMENT"
]

# Narrative section types to extract
NARRATIVE_SECTIONS = [
    "BUSINESS_DESCRIPTION",
    "RISK_FACTORS",
    "MD_AND_A"  # Management Discussion and Analysis
]

# Logging configuration
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

print("DEBUG DB_USER:", DB_USER)
print("DEBUG DB_PASSWORD:", repr(DB_PASSWORD))
print("DEBUG DATABASE_URL:", DATABASE_URL)
