# SEC Financial Insights Platform

A business-friendly financial analytics tool that digests SEC 10-K and 10-Q filings to provide actionable insights.

## Features

- **Automated Data Acquisition**: Fetches filings from official SEC EDGAR API w/ rate limiting
- **Dual Storage Architecture**: Stores raw filings on disk and structured data in MySQL
- **Smart Extraction**: Parses XBRL for financials and HTML for narratives (MD&A, Risk Factors)
- **Time-Series Analysis**: Normalizes data to create comparable historical views
- **Business Insights**: Generates plain-English reports on Liquidity, Profitability, and Solvency

## Setup

1. **Prerequisites**
   - Python 3.8+
   - MySQL Server

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Database**
   - Create a MySQL database (default: `sec_financial_insights`)
   - Update `config.py` or set env vars `DB_USER`, `DB_PASSWORD` if needed.

4. **Initialize System**
   ```bash
   python main.py init-db
   ```

## Usage

### Run Full Pipeline (Recommended)
Fetches data, extracts insights, and generates a report in one go.

```bash
python main.py pipeline --ticker AAPL --count 4
```

### Individual Commands

**Fetch Filings**
```bash
python main.py fetch --ticker MSFT --type 10-K --count 3
```

**Generate Report** (Analysis only)
```bash
python main.py analyze --ticker MSFT
```

## Architecture

- **`main.py`**: CLI Entry point
- **`filing_fetcher.py`**: Downloads raw documents
- **`sec_client.py`**: Handles API communication
- **`data_extractor.py`**: Orchestrates parsing (XBRL/HTML)
- **`metrics_calculator.py`**: Computes financial ratios
- **`insights_generator.py`**: Produces text reports

## Disclaimer
This tool provides descriptive analytics only. No investment advice, prediction models, or trading signals are included.
