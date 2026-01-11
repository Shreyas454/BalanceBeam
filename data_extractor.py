"""
Data Extractor Module
Orchestrates the extraction of structured data from filings and supports the ETL pipeline.
"""
import logging
import os
from typing import List, Dict, Optional
from datetime import datetime

from config import RAW_FILINGS_DIR
from models import (
    Filing, Company, FinancialStatement, 
    NarrativeSection
)
from database import get_db_session
from sec_client import sec_client
from xbrl_parser import XbrlParser
from html_parser import HtmlParser

logger = logging.getLogger(__name__)


class DataExtractor:
    """
    Orchestrates extraction of financial and narrative data
    """
    
    def __init__(self):
        self.session = get_db_session()
        self.xbrl_parser = XbrlParser()
        self.html_parser = HtmlParser()
        
    def process_company_financials(self, ticker: str):
        """
        Fetch and store structured financial data for a company using SEC API Facts.
        This is more robust than parsing individual XBRL files.
        """
        try:
            ticker = ticker.upper()
            company = self.session.query(Company).filter_by(ticker=ticker).first()
            if not company:
                logger.error(f"Company {ticker} not found in database. Run fetcher first.")
                return

            logger.info(f"Fetching company facts for {ticker}...")
            facts = sec_client.get_company_facts(company.cik)
            
            # We need to map these facts to specific filings we have in our DB
            # Get all filings for this company to match dates
            filings = self.session.query(Filing).filter_by(company_id=company.id).all()
            filings_by_date = {f.period_end_date: f for f in filings}
            
            logger.info(f"Processing financials for {len(filings)} filings...")
            
            for period_date, filing in filings_by_date.items():
                period_str = period_date.strftime("%Y-%m-%d")
                
                # Extract data for this specific period
                extracted_data = self.xbrl_parser.extract_from_api_facts(facts, period_str)
                
                if not extracted_data:
                    logger.warning(f"No financial data found for {ticker} period {period_str}")
                    continue
                    
                # Store in database
                # First delete existing to avoid duplicates if re-running
                self.session.query(FinancialStatement).filter_by(filing_id=filing.id).delete()
                
                for item in extracted_data:
                    fs = FinancialStatement(
                        filing_id=filing.id,
                        statement_type="INCOME_STATEMENT", # We don't distinguish BS/IS in this simple extractor
                        line_item=item["line_item"],
                        value=item["value"],
                        unit=item["unit"],
                        period_end_date=period_date
                    )
                    self.session.add(fs)
                
                logger.info(f"Stored {len(extracted_data)} financial items for {ticker} {period_str}")
                
            self.session.commit()
            
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error processing financials for {ticker}: {e}")
            raise

    def process_filing_narratives(self, filing_id: int):
        """
        Extract narrative sections from a specific filing's locally stored raw file
        """
        try:
            filing = self.session.query(Filing).get(filing_id)
            if not filing:
                logger.error(f"Filing ID {filing_id} not found")
                return
                
            if not filing.raw_file_path or not os.path.exists(filing.raw_file_path):
                logger.warning(f"Raw file not found for filing {filing.accession_number}")
                return
                
            logger.info(f"Extracting narratives from {filing.accession_number}...")
            
            # Parse HTML
            sections = self.html_parser.parse_filing(filing.raw_file_path, filing.filing_type)
            
            if not sections:
                logger.warning("No narrative sections extracted")
                return
                
            # Store in database
            # Clear existing first
            self.session.query(NarrativeSection).filter_by(filing_id=filing.id).delete()
            
            for section_type, content in sections.items():
                if len(content) > 50: # Minimum content length check
                    ns = NarrativeSection(
                        filing_id=filing.id,
                        section_type=section_type,
                        content=content
                    )
                    self.session.add(ns)
            
            self.session.commit()
            logger.info(f"Stored {len(sections)} narrative sections")
            
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error processing narratives for filing {filing_id}: {e}")
            raise

    def run_pipeline(self, ticker: str):
        """
        Run full extraction pipeline for a company
        """
        logger.info(f"Starting extraction pipeline for {ticker}")
        
        # 1. Process Financials (Bulk via API)
        self.process_company_financials(ticker)
        
        # 2. Process Narratives (Per filing from local files)
        company = self.session.query(Company).filter_by(ticker=ticker.upper()).first()
        if company:
            filings = self.session.query(Filing).filter_by(company_id=company.id).all()
            for filing in filings:
                self.process_filing_narratives(filing.id)
                
        logger.info("Extraction pipeline complete")

    def close(self):
        self.session.close()
