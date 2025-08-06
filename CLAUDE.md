# Stock Table Mapper

A Python GUI application for analyzing stock returns with Z-score analysis and news headline integration.

## Project Overview

This application provides:
- GUI interface for stock ticker input
- Historical stock data retrieval using yfinance
- Z-score calculation based on 1-year rolling statistics
- Table display showing dates, returns, and news headlines
- Automated news headline generation for high Z-score events using LLM

## Architecture

### Data Storage
- **SQLite database** for persistent storage and caching
- **Multi-level caching**: Memory → SQLite → API calls
- **Tables**: stock_data, news_headlines, watchlist, cache_metadata

### Key Components
- `StockDataManager`: Core data management and caching
- `StockDatabase`: Database schema and operations
- GUI: Stock ticker input and results table display
- LLM Integration: News headline generation for anomalous dates

### Z-Score Logic
- Calculate daily returns from closing prices
- Rolling 252-day (1 year) mean and standard deviation
- Z-score = (daily_return - rolling_mean) / rolling_std
- Threshold (default: 2.0) determines which dates need headlines

## Setup and Usage

### Initial Setup (One-time)
```python
from database import StockDataManager

manager = StockDataManager()
watchlist = ['AAPL', 'GOOGL', 'MSFT', 'TSLA']
manager.run_initial_setup(watchlist)
```

### Daily Updates (Production)
```python
manager.run_daily_updates()
```

### Testing
```bash
python test_setup.py
```

## File Structure
```
stock_table_mapper/
├── database.py          # Core data management classes
├── test_setup.py        # Test script for initial setup
├── stock_app.db         # SQLite database (created on first run)
└── CLAUDE.md           # This documentation
```

## Dependencies
- pandas
- yfinance
- sqlite3 (built-in)
- numpy
- tkinter (for GUI)
- logging (built-in)

## Development Status
- ✅ Database schema and data management
- ✅ yfinance integration
- ✅ Z-score calculation
- ✅ Initial setup and daily update logic
- 🔄 GUI implementation (pending)
- 🔄 LLM integration for headlines (pending)

## Configuration
- **Z-score threshold**: 2.0 (configurable)
- **Historical data**: 3 years for initial load (actionable data for recent 2 years)
- **Rolling window**: 252 trading days (1 year)
- **Cache expiry**: 1 hour for memory cache
- **Database**: Local SQLite file

## Notes
- First run requires initial data load for entire watchlist
- Production mode updates daily on trading days only
- Headlines column exists in schema but initially empty
- High Z-score dates are candidates for LLM headline generation