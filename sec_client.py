"""
SEC EDGAR API Client
Handles communication with SEC servers with proper rate limiting and user-agent compliance.
"""
import time
import requests
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union, Any
import json

from config import (
    SEC_EDGAR_BASE_URL,
    SEC_EDGAR_SEARCH_URL,
    SEC_USER_AGENT,
    SEC_RATE_LIMIT_REQUESTS,
    SEC_RATE_LIMIT_PERIOD
)

logger = logging.getLogger(__name__)


class RateLimiter:
    """Simple token bucket rate limiter"""
    
    def __init__(self, max_requests: int, period_seconds: float):
        self.max_requests = max_requests
        self.period_seconds = period_seconds
        self.tokens = max_requests
        self.last_update = time.time()
        
    def wait_for_token(self):
        """Wait until a token is available"""
        while True:
            now = time.time()
            time_passed = now - self.last_update
            
            # Replenish tokens based on time passed
            new_tokens = time_passed * (self.max_requests / self.period_seconds)
            if new_tokens > 0:
                self.tokens = min(self.max_requests, self.tokens + new_tokens)
                self.last_update = now
            
            if self.tokens >= 1:
                self.tokens -= 1
                return
            
            # Wait a bit before checking again
            sleep_time = (1 - self.tokens) * (self.period_seconds / self.max_requests)
            if sleep_time > 0:
                time.sleep(sleep_time)


class SecClient:
    """Client for interacting with SEC EDGAR API"""
    
    def __init__(self):
        self.headers = {
            "User-Agent": SEC_USER_AGENT,
            "Accept-Encoding": "gzip, deflate",
            "Host": "data.sec.gov"
        }
        # Initialize rate limiter
        self.rate_limiter = RateLimiter(SEC_RATE_LIMIT_REQUESTS, SEC_RATE_LIMIT_PERIOD)
        logger.info(f"SEC Client initialized with User-Agent: {SEC_USER_AGENT}")

    def _make_request(self, url: str, params: Optional[Dict] = None, is_binary: bool = False) -> Union[Dict, bytes, str]:
        """Make a rate-limited request to SEC API"""
        self.rate_limiter.wait_for_token()
        
        try:
            logger.debug(f"Requesting URL: {url}")
            response = requests.get(url, headers=self.headers, params=params, timeout=30)
            response.raise_for_status()
            
            if is_binary:
                return response.content
            
            content_type = response.headers.get("Content-Type", "")
            if "application/json" in content_type:
                return response.json()
            else:
                return response.text
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Error requesting {url}: {e}")
            raise

    def get_company_tickers(self) -> Dict[str, Any]:
        """
        Download comprehensive list of company tickers and CIKs
        Returns mapping of ticker -> CIK and CIK -> ticker
        """
        # The SEC provides a JSON file with all tickers
        url = "https://www.sec.gov/files/company_tickers.json"
        # Note: www.sec.gov usually requires different host header or none for this file
        # But we'll try with standard headers first, adjusting if needed
        # We might need to override the Host header for www.sec.gov
        headers = self.headers.copy()
        headers["Host"] = "www.sec.gov"
        
        self.rate_limiter.wait_for_token()
        try:
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            # Convert the list-like dict to more usable formats
            # SEC format: {"0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."}, ...}
            
            ticker_map = {} # Ticker -> CIK
            
            for _, entry in data.items():
                cik = str(entry["cik_str"]).zfill(10)
                ticker = entry["ticker"].upper()
                title = entry["title"]
                
                ticker_map[ticker] = {
                    "cik": cik,
                    "title": title
                }
                
            return ticker_map
            
        except Exception as e:
            logger.error(f"Failed to fetch company tickers: {e}")
            raise

    def get_company_submissions(self, cik: str) -> Dict[str, Any]:
        """
        Get recent filings for a company (submissions endpoint)
        CIK must be 10 digits
        """
        cik_padded = str(cik).zfill(10)
        url = f"{SEC_EDGAR_SEARCH_URL}/CIK{cik_padded}.json"
        
        return self._make_request(url)

    def get_company_facts(self, cik: str) -> Dict[str, Any]:
        """
        Get XBRL facts for a company
        """
        cik_padded = str(cik).zfill(10)
        url = f"{SEC_EDGAR_BASE_URL}/api/xbrl/companyfacts/CIK{cik_padded}.json"
        
        return self._make_request(url)
        
    def get_company_concept(self, cik: str, taxonomy: str, tag: str) -> Dict[str, Any]:
        """
        Get specific XBRL concept data (e.g., us-gaap/Assets)
        """
        cik_padded = str(cik).zfill(10)
        url = f"{SEC_EDGAR_BASE_URL}/api/xbrl/companyconcept/CIK{cik_padded}/{taxonomy}/{tag}.json"
        
        return self._make_request(url)

    def download_filing(self, url: str) -> bytes:
        """
        Download raw filing content from a URL
        Example URL: https://www.sec.gov/Archives/edgar/data/320193/000032019323000106/aapl-20230930.htm
        """
        # Ensure we're using the correct host for Archives
        headers = self.headers.copy()
        headers["Host"] = "www.sec.gov"
        
        self.rate_limiter.wait_for_token()
        try:
            logger.info(f"Downloading filing from {url}")
            response = requests.get(url, headers=headers, timeout=60, stream=True)
            response.raise_for_status()
            return response.content
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to download filing: {e}")
            raise


# Global instance
sec_client = SecClient()
