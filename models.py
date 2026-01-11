"""
Database models for SEC Financial Insights Platform
"""
from sqlalchemy import Column, Integer, String, Text, Date, Numeric, ForeignKey, DateTime, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class Company(Base):
    """Company information from SEC"""
    __tablename__ = 'companies'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    cik = Column(String(10), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    ticker = Column(String(10), index=True)
    sic = Column(String(4))  # Standard Industrial Classification
    industry = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    filings = relationship("Filing", back_populates="company", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Company(cik='{self.cik}', name='{self.name}', ticker='{self.ticker}')>"


class Filing(Base):
    """SEC filing metadata"""
    __tablename__ = 'filings'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey('companies.id'), nullable=False)
    accession_number = Column(String(25), unique=True, nullable=False, index=True)
    filing_type = Column(String(10), nullable=False, index=True)  # 10-K, 10-Q
    filing_date = Column(Date, nullable=False, index=True)
    period_end_date = Column(Date, nullable=False, index=True)  # Fiscal period covered
    fiscal_year = Column(Integer, index=True)
    fiscal_quarter = Column(Integer)  # 1, 2, 3, 4 (NULL for 10-K annual)
    document_url = Column(String(500))
    raw_file_path = Column(String(500))  # Path to stored raw filing
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    company = relationship("Company", back_populates="filings")
    financial_statements = relationship("FinancialStatement", back_populates="filing", cascade="all, delete-orphan")
    narrative_sections = relationship("NarrativeSection", back_populates="filing", cascade="all, delete-orphan")
    financial_metrics = relationship("FinancialMetric", back_populates="filing", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('idx_company_filing_date', 'company_id', 'filing_date'),
        Index('idx_company_period', 'company_id', 'period_end_date'),
    )
    
    def __repr__(self):
        return f"<Filing(accession='{self.accession_number}', type='{self.filing_type}', date='{self.filing_date}')>"


class FinancialStatement(Base):
    """Normalized financial statement line items"""
    __tablename__ = 'financial_statements'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    filing_id = Column(Integer, ForeignKey('filings.id'), nullable=False)
    statement_type = Column(String(50), nullable=False, index=True)  # BALANCE_SHEET, INCOME_STATEMENT, CASH_FLOW_STATEMENT
    line_item = Column(String(255), nullable=False, index=True)  # Standardized name (e.g., "Total Assets", "Revenue")
    value = Column(Numeric(20, 2))  # Financial value
    unit = Column(String(10), default='USD')  # Currency
    period_end_date = Column(Date, nullable=False, index=True)
    
    # Relationships
    filing = relationship("Filing", back_populates="financial_statements")
    
    __table_args__ = (
        Index('idx_filing_statement_type', 'filing_id', 'statement_type'),
        Index('idx_line_item_date', 'line_item', 'period_end_date'),
    )
    
    def __repr__(self):
        return f"<FinancialStatement(statement='{self.statement_type}', item='{self.line_item}', value={self.value})>"


class NarrativeSection(Base):
    """Extracted narrative sections from filings"""
    __tablename__ = 'narrative_sections'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    filing_id = Column(Integer, ForeignKey('filings.id'), nullable=False)
    section_type = Column(String(50), nullable=False, index=True)  # BUSINESS_DESCRIPTION, RISK_FACTORS, MD_AND_A
    content = Column(Text)  # Plain text content
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    filing = relationship("Filing", back_populates="narrative_sections")
    
    __table_args__ = (
        Index('idx_filing_section', 'filing_id', 'section_type'),
    )
    
    def __repr__(self):
        return f"<NarrativeSection(section='{self.section_type}', filing_id={self.filing_id})>"


class FinancialMetric(Base):
    """Calculated financial metrics and ratios"""
    __tablename__ = 'financial_metrics'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    filing_id = Column(Integer, ForeignKey('filings.id'), nullable=False)
    metric_name = Column(String(100), nullable=False, index=True)  # e.g., "Current Ratio", "ROE", "Debt to Equity"
    metric_value = Column(Numeric(20, 4))
    metric_category = Column(String(50), index=True)  # LIQUIDITY, PROFITABILITY, LEVERAGE, EFFICIENCY
    period_end_date = Column(Date, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    filing = relationship("Filing", back_populates="financial_metrics")
    
    __table_args__ = (
        Index('idx_filing_metric', 'filing_id', 'metric_name'),
        Index('idx_metric_date', 'metric_name', 'period_end_date'),
    )
    
    def __repr__(self):
        return f"<FinancialMetric(metric='{self.metric_name}', value={self.metric_value})>"
