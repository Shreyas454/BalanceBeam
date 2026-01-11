"""
Metrics Calculator and Time Series Builder
Calculates financial ratios and prepares data for analysis
"""
import logging
import pandas as pd
from typing import List, Dict, Optional
from sqlalchemy import func

from models import (
    Filing, Company, FinancialStatement, 
    FinancialMetric
)
from database import get_db_session

logger = logging.getLogger(__name__)


class MetricsCalculator:
    """
    Calculates financial metrics and ratios from stored statements
    """
    
    def __init__(self):
        self.session = get_db_session()
        
    def calculate_metrics_for_filing(self, filing_id: int):
        """
        Calculate standard financial ratios for a single filing
        """
        try:
            filing = self.session.query(Filing).get(filing_id)
            if not filing:
                return

            # Fetch all financial items for this filing
            items = self.session.query(FinancialStatement).filter_by(filing_id=filing_id).all()
            
            # Convert to dictionary for easy lookup: {LineItem: Value}
            data = {item.line_item: float(item.value) for item in items}
            
            metrics = []
            
            # Helper to get value securely
            def get_val(key):
                return data.get(key, 0.0)

            # --- LIQUIDITY RATIOS ---
            current_assets = get_val("CurrentAssets")
            current_liabilities = get_val("CurrentLiabilities")
            
            if current_liabilities != 0:
                metrics.append({
                    "name": "Current Ratio",
                    "value": current_assets / current_liabilities,
                    "category": "LIQUIDITY"
                })
                
                # Quick Ratio (Simplified: (Current Assets - Inventory) / Current Liabilities)
                # Note: We need Inventory extracted to do this properly. 
                # For MVP, we'll try if we had it, else skip.
                # data.get("Inventory") ... 
                pass

            # --- PROFITABILITY RATIOS ---
            revenue = get_val("Revenue")
            net_income = get_val("NetIncome")
            equity = get_val("StockholdersEquity")
            assets = get_val("Assets")
            
            if revenue != 0:
                metrics.append({
                    "name": "Net Profit Margin",
                    "value": net_income / revenue,
                    "category": "PROFITABILITY"
                })
                
            if equity != 0:
                 metrics.append({
                    "name": "Return on Equity (ROE)",
                    "value": net_income / equity,
                    "category": "PROFITABILITY"
                })
            
            if assets != 0:
                 metrics.append({
                    "name": "Return on Assets (ROA)",
                    "value": net_income / assets,
                    "category": "PROFITABILITY"
                })

            # --- LEVERAGE RATIOS ---
            total_liabilities = get_val("Liabilities")
            if equity != 0:
                metrics.append({
                    "name": "Debt to Equity",
                    "value": total_liabilities / equity,
                    "category": "LEVERAGE"
                })

            # Store computed metrics
            # Clear old ones first
            self.session.query(FinancialMetric).filter_by(filing_id=filing_id).delete()
            
            for m in metrics:
                metric = FinancialMetric(
                    filing_id=filing_id,
                    metric_name=m["name"],
                    metric_value=m["value"],
                    metric_category=m["category"],
                    period_end_date=filing.period_end_date
                )
                self.session.add(metric)
            
            self.session.commit()
            logger.info(f"Calculated {len(metrics)} metrics for filing {filing.accession_number}")
            
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error calculating metrics for filing {filing_id}: {e}")
            raise


class TimeSeriesBuilder:
    """
    Builds analysis-ready datasets
    """
    
    def __init__(self):
        self.session = get_db_session()
        
    def get_company_financials_df(self, ticker: str) -> pd.DataFrame:
        """
        Get a DataFrame of all financial statements over time
        """
        ticker = ticker.upper()
        
        # SQL query to get data joined with filing dates
        query = self.session.query(
            FinancialStatement.period_end_date,
            FinancialStatement.line_item,
            FinancialStatement.value
        ).join(Filing).join(Company).filter(Company.ticker == ticker)
        
        df = pd.read_sql(query.statement, self.session.bind)
        
        if df.empty:
            return pd.DataFrame()
            
        # Pivot: Date as index, Line Items as columns
        pivot_df = df.pivot_table(
            index="period_end_date", 
            columns="line_item", 
            values="value", 
            aggfunc="first" # Should be unique per date/item
        )
        
        return pivot_df.sort_index()

    def get_company_metrics_df(self, ticker: str) -> pd.DataFrame:
        """
        Get a DataFrame of calculated metrics over time
        """
        ticker = ticker.upper()
        
        query = self.session.query(
            FinancialMetric.period_end_date,
            FinancialMetric.metric_name,
            FinancialMetric.metric_value
        ).join(Filing).join(Company).filter(Company.ticker == ticker)
        
        df = pd.read_sql(query.statement, self.session.bind)
        
        if df.empty:
            return pd.DataFrame()
            
        pivot_df = df.pivot_table(
            index="period_end_date", 
            columns="metric_name", 
            values="metric_value"
        )
        
        return pivot_df.sort_index()

    def close(self):
        self.session.close()
