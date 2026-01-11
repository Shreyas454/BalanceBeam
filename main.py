"""
SEC Financial Insights Platform
Main entry point for the CLI application
"""
import argparse
import sys
import logging
from datetime import datetime

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

from database import init_database
from filing_fetcher import FilingFetcher
from data_extractor import DataExtractor
from metrics_calculator import MetricsCalculator
from insights_generator import InsightsGenerator

def main():
    parser = argparse.ArgumentParser(description="SEC Financial Insights Platform")
    
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    # Init DB command
    init_parser = subparsers.add_parser("init-db", help="Initialize database tables")
    
    # Fetch command
    fetch_parser = subparsers.add_parser("fetch", help="Fetch 10-K/10-Q filings")
    fetch_parser.add_argument("--ticker", required=True, help="Company ticker symbol (e.g. AAPL)")
    fetch_parser.add_argument("--count", type=int, default=5, help="Number of recent filings to fetch")
    fetch_parser.add_argument("--type", default="ALL", choices=["10-K", "10-Q", "ALL"], help="Filing type")
    
    # Analyze command
    analyze_parser = subparsers.add_parser("analyze", help="Run analysis and generate report")
    analyze_parser.add_argument("--ticker", required=True, help="Company ticker symbol")
    
    # Pipeline command (fetch + analyze)
    pipeline_parser = subparsers.add_parser("pipeline", help="Run full pipeline: fetch -> extract -> analyze")
    pipeline_parser.add_argument("--ticker", required=True, help="Company ticker symbol")
    pipeline_parser.add_argument("--count", type=int, default=5, help="Number of filings")
    
    args = parser.parse_args()
    
    if args.command == "init-db":
        init_database()
        print("Database initialized.")
        
    elif args.command == "fetch":
        fetcher = FilingFetcher()
        try:
            print(f"Fetching filings for {args.ticker}...")
            filings = fetcher.fetch_filings(args.ticker, args.type, args.count)
            print(f"Downloaded {len(filings)} filings.")
        finally:
            fetcher.close()
            
    elif args.command == "analyze":
        # Extraction
        extractor = DataExtractor()
        try:
            print(f"Extracting data for {args.ticker}...")
            extractor.run_pipeline(args.ticker)
        finally:
            extractor.close()
            
        # Calculation
        # We need filing IDs for metrics calc. This is a bit disjointed in the CLI flow 
        # but efficient in the backend. 
        # Actually MetricsCalculator works per filing.
        # Let's just create a helper to update all metrics for a company
        
        # Reporting
        generator = InsightsGenerator()
        try:
            # Re-calculate metrics first? Ideally yes.
            # Simplified: calculate metrics for all filings of this company
            # We would need to expose a method for that.
            # For MVP, assume extraction stored the base financials, 
            # now we need to trigger Metric Calculation.
            
            # Helper to trigger calc
            # We need to access DB to get filings
            print("Recalculating financial metrics...")
            from models import Company, Filing
            from database import get_db_session
            
            session = get_db_session()
            filing_ids = []
            try:
                company = session.query(Company).filter_by(ticker=args.ticker.upper()).first()
                if company:
                    fs = session.query(Filing).filter_by(company_id=company.id).all()
                    filing_ids = [f.id for f in fs]
            finally:
                session.close()
            
            if filing_ids:
                calc = MetricsCalculator()
                for fid in filing_ids:
                    calc.calculate_metrics_for_filing(fid)
            
            report = generator.generate_company_report(args.ticker)
            print("\n" + report)
        finally:
            generator.close()
            
    elif args.command == "pipeline":
        # 0. Init DB (safe to run multiple times? create_all checks handling)
        # 0. Init DB (safe to run multiple times? create_all checks handling)
        # Skipped in pipeline to avoid re-init logic
        pass
        
        # 1. Fetch
        fetcher = FilingFetcher()
        try:
            print(f"=== STEP 1: FETCHING FILINGS FOR {args.ticker} ===")
            fetcher.fetch_filings(args.ticker, "ALL", args.count)
        finally:
            fetcher.close()
            
        # 2. Extract
        extractor = DataExtractor()
        try:
            print(f"\n=== STEP 2: EXTRACTING DATA ===")
            extractor.run_pipeline(args.ticker)
        finally:
            extractor.close()
            
        # 3. Metrics
        print(f"\n=== STEP 3: CALCULATING METRICS ===")
        from models import Company, Filing
        from database import get_db_session
        
        session = get_db_session()
        filing_ids = []
        try:
            company = session.query(Company).filter_by(ticker=args.ticker.upper()).first()
            if company:
                fs = session.query(Filing).filter_by(company_id=company.id).all()
                filing_ids = [f.id for f in fs]
        finally:
            session.close()
            
        if filing_ids:
            calc = MetricsCalculator()
            for fid in filing_ids:
                calc.calculate_metrics_for_filing(fid)
            
        # 4. Report
        print(f"\n=== STEP 4: GENERATING INSIGHTS ===")
        generator = InsightsGenerator()
        try:
            report = generator.generate_company_report(args.ticker)
            print("\n" + report)
        finally:
            generator.close()
            
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
