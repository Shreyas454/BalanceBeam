"""
Insights Generator
Produces plain-English business insights from financial data
"""
import logging
import pandas as pd
from typing import List, Dict, Optional
from tabulate import tabulate

from metrics_calculator import TimeSeriesBuilder

logger = logging.getLogger(__name__)


class InsightsGenerator:
    """
    Generates human-readable financial insights and summaries
    """
    
    def __init__(self):
        self.ts_builder = TimeSeriesBuilder()
        
    def generate_company_report(self, ticker: str) -> str:
        """
        Generate a full text report for a company
        """
        ticker = ticker.upper()
        report = []
        
        report.append(f"FINANCIAL ANALYSIS REPORT: {ticker}")
        report.append("=" * 40)
        report.append("")
        
        # 1. Financial Health Summary
        metrics_df = self.ts_builder.get_company_metrics_df(ticker)
        
        if metrics_df.empty:
            return f"No data available for {ticker}. Please fetch filings first."
            
        # Get most recent period
        latest_date = metrics_df.index[-1]
        latest_metrics = metrics_df.loc[latest_date]
        
        report.append(f"Latest Period: {latest_date.strftime('%Y-%m-%d')}")
        report.append("-" * 20)
        
        # Liquidity Analysis
        current_ratio = latest_metrics.get("Current Ratio")
        if pd.notna(current_ratio):
            status = "Healthy" if current_ratio > 1.5 else "Caution" if current_ratio > 1.0 else "Risk"
            report.append(f"Liquidity (Current Ratio): {current_ratio:.2f} - {status}")
            if status == "Risk":
                report.append("  > The company may face challenges meeting short-term obligations.")
        
        # Profitability Analysis
        profit_margin = latest_metrics.get("Net Profit Margin")
        if pd.notna(profit_margin):
            report.append(f"Profitability (Net Margin): {profit_margin:.1%}")
            
        roe = latest_metrics.get("Return on Equity (ROE)")
        if pd.notna(roe):
            report.append(f"Efficiency (ROE): {roe:.1%}")
            
        # Leverage Analysis
        de_ratio = latest_metrics.get("Debt to Equity")
        if pd.notna(de_ratio):
            report.append(f"Leverage (Debt/Equity): {de_ratio:.2f}")
            
        report.append("")
        
        # 2. Trend Analysis (Last 3 periods)
        report.append("TREND ANALYSIS (Recent Periods)")
        report.append("-" * 30)
        
        recent_df = metrics_df.tail(3)
        if len(recent_df) > 1:
            for col in recent_df.columns:
                series = recent_df[col]
                start_val = series.iloc[0]
                end_val = series.iloc[-1]
                
                if pd.isna(start_val) or pd.isna(end_val):
                    continue
                    
                change = (end_val - start_val) / abs(start_val) if start_val != 0 else 0
                direction = "IMPROVING" if change > 0 else "DECLINING"
                
                # Context aware direction (e.g. Debt going up is usually bad?)
                # Simplified: increasing profit is good
                if col in ["Net Profit Margin", "Return on Equity (ROE)", "Current Ratio"]:
                    trend_icon = "↑" if change > 0 else "↓"
                else:
                    trend_icon = "→"
                    
                report.append(f"{col}: {start_val:.2f} -> {end_val:.2f} ({change:+.1%}) {trend_icon}")
        else:
            report.append("Insufficient data for trend analysis.")
            
        report.append("")
        
        # 3. Financial Data Table
        report.append("DETAILED METRICS")
        report.append(tabulate(metrics_df.tail(5), headers="keys", tablefmt="simple", floatfmt=".2f"))
        
        return "\n".join(report)

    def close(self):
        self.ts_builder.close()
