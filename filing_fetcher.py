"""
Filing Fetcher Module
Orchestrates downloading and storing SEC filings
"""
import os
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple

from config import (
    RAW_FILINGS_DIR, 
    SUPPORTED_FILING_TYPES
)
from sec_client import sec_client
from models import Filing, Company
from database import get_db_session

logger = logging.getLogger(__name__)


class FilingFetcher:
    """
    Manages the retrieval and storage of SEC filings
    """
    
    def __init__(self):
        self.session = get_db_session()
        
    def get_company_info(self, ticker: str) -> Dict:
        """
        Resolve ticker to CIK and company name
        """
        try:
            ticker = ticker.upper()
            logger.info(f"Looking up CIK for {ticker}...")
            
            # In a real app we might cache this, but for now fetch fresh
            ticker_map = sec_client.get_company_tickers()
            
            if ticker not in ticker_map:
                raise ValueError(f"Ticker {ticker} not found in SEC database")
                
            info = ticker_map[ticker]
            logger.info(f"Found {ticker}: CIK {info['cik']} - {info['title']}")
            return info
            
        except Exception as e:
            logger.error(f"Error fetching company info: {e}")
            raise

    def get_or_create_company(self, ticker: str) -> Company:
        """
        Get existing company from DB or create new one from SEC data
        """
        try:
            ticker = ticker.upper()
            company = self.session.query(Company).filter_by(ticker=ticker).first()
            
            if company:
                logger.info(f"Company {ticker} found in database")
                return company
            
            # Fetch from SEC
            info = self.get_company_info(ticker)
            
            company = Company(
                cik=info['cik'],
                name=info['title'],
                ticker=ticker
            )
            self.session.add(company)
            self.session.commit()
            logger.info(f"Created new company record for {ticker}")
            
            return company
            
        except Exception as e:
            self.session.rollback()
            logger.error(f"Failed to get/create company: {e}")
            raise

    def fetch_filings(self, ticker: str, filing_type: str = "10-K", count: int = 5) -> List[Filing]:
        """
        Fetch recent filings for a company
        """
        if filing_type not in SUPPORTED_FILING_TYPES and filing_type != "ALL":
             logger.warning(f"Unsupported filing type: {filing_type}. Supported: {SUPPORTED_FILING_TYPES}")
        
        company = self.get_or_create_company(ticker)
        submissions = sec_client.get_company_submissions(company.cik)
        
        if 'filings' not in submissions or 'recent' not in submissions['filings']:
            logger.warning(f"No recent filings found for {ticker}")
            return []
            
        recent = submissions['filings']['recent']
        
        # Structure of 'recent': {'accessionNumber': [...], 'filingDate': [...], ...}
        # It's a columnar format, so we need to iterate by index
        
        filings_processed = []
        
        num_entries = len(recent['accessionNumber'])
        logger.info(f"Scanning {num_entries} recent filings for {ticker}...")
        
        found_count = 0
        
        for i in range(num_entries):
            if found_count >= count:
                break
                
            form = recent['form'][i]
            
            if form not in ["10-K", "10-Q"]:
                continue
            
            # Filter by type
            if filing_type != "ALL" and form != filing_type:
                continue
                
            accession = recent['accessionNumber'][i]
            date_str = recent['filingDate'][i]
            report_date_str = recent['reportDate'][i] # Period end date usually
            primary_doc = recent['primaryDocument'][i]
            
            # Check if we already have this filing
            existing = self.session.query(Filing).filter_by(accession_number=accession).first()
            if existing:
                logger.info(f"Skipping existing filing {accession} ({form})")
                filings_processed.append(existing)
                found_count += 1
                continue
            
            logger.info(f"Processing new filing {accession} ({form})...")
            
            # Construct download URL
            # Format: https://www.sec.gov/Archives/edgar/data/{cik_no_pad}/{accession_no_dash}/{primary_doc}
            cik_no_pad = int(company.cik) # Remove leading zeros
            accession_no_dash = accession.replace("-", "")
            
            file_url = f"https://www.sec.gov/Archives/edgar/data/{cik_no_pad}/{accession_no_dash}/{primary_doc}"
            
            # Download file
            try:
                content = sec_client.download_filing(file_url)
                
                # Save to disk
                save_dir = RAW_FILINGS_DIR / company.cik / form / accession
                save_dir.mkdir(parents=True, exist_ok=True)
                
                filename = primary_doc
                file_path = save_dir / filename
                
                with open(file_path, "wb") as f:
                    f.write(content)
                    
                # Store metadata in DB
                filing_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                period_date = datetime.strptime(report_date_str, "%Y-%m-%d").date() if report_date_str else filing_date
                
                # Determine fiscal info (simplified)
                fiscal_year = period_date.year
                fiscal_quarter = None
                if form == "10-Q":
                    # Estimate quarter based on month
                    month = period_date.month
                    fiscal_quarter = (month - 1) // 3 + 1
                
                new_filing = Filing(
                    company_id=company.id,
                    accession_number=accession,
                    filing_type=form,
                    filing_date=filing_date,
                    period_end_date=period_date,
                    fiscal_year=fiscal_year,
                    fiscal_quarter=fiscal_quarter,
                    document_url=file_url,
                    raw_file_path=str(file_path)
                )
                
                self.session.add(new_filing)
                self.session.commit()
                
                filings_processed.append(new_filing)
                found_count += 1
                logger.info(f"Successfully saved {form} filed on {date_str}")
                
            except Exception as e:
                logger.error(f"Failed to process filing {accession}: {e}")
                self.session.rollback()
                continue
                
        return filings_processed

    def close(self):
        """Close database session"""
        self.session.close()
