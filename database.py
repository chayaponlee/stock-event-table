import sqlite3
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta
import numpy as np
from typing import List, Optional, Tuple, Dict
import logging
import os
import json
from openai import OpenAI
from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class StockDatabase:
    def __init__(self, db_path: str = "stock_app.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database with required tables"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Stock data table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS stock_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticker TEXT NOT NULL,
                    date DATE NOT NULL,
                    open_price REAL,
                    high_price REAL,
                    low_price REAL,
                    close_price REAL,
                    volume INTEGER,
                    daily_return REAL,
                    z_score REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(ticker, date)
                )
            ''')
            
            # News headlines table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS news_headlines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticker TEXT NOT NULL,
                    date DATE NOT NULL,
                    headline TEXT,
                    z_score_threshold REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(ticker, date)
                )
            ''')
            
            # Cache metadata table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS cache_metadata (
                    ticker TEXT PRIMARY KEY,
                    last_updated TIMESTAMP,
                    first_date DATE,
                    last_date DATE,
                    total_records INTEGER,
                    is_initial_load_complete BOOLEAN DEFAULT 0
                )
            ''')
            
            # Watchlist table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS watchlist (
                    ticker TEXT PRIMARY KEY,
                    company_name TEXT,
                    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT 1
                )
            ''')
            
            # Create indexes for better performance
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_stock_ticker_date ON stock_data(ticker, date)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_news_ticker_date ON news_headlines(ticker, date)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_stock_zscore ON stock_data(ticker, z_score)')
            
            conn.commit()
            logger.info("Database initialized successfully")

class StockDataManager:
    def __init__(self, db_path: str = None, config_path: str = "config.json"):
        if db_path is None:
            db_path = self.find_database_path()
        
        self.db = StockDatabase(db_path)
        self.config_path = config_path
        self.config = self.load_config()
        self.memory_cache = {}
        self.cache_expiry = timedelta(hours=self.config['data_settings']['cache_hours'])
    
    def find_database_path(self) -> str:
        """Find the database path, checking shared Google Drive first, then local fallback"""
        # Potential Google Drive paths to check
        possible_paths = []
        
        # Get user's home directory
        home = os.path.expanduser("~")
        
        # Google Drive paths to try (different formats for different setups)
        google_drive_patterns = [
            # Shared folder pattern (like yours)
            f"{home}/Library/CloudStorage/GoogleDrive-*/shortcut-targets-by-id/*/Apps/stock_table_mapper_app/stock_app.db",
            f"{home}/Library/CloudStorage/GoogleDrive-*/.shortcut-targets-by-id/*/Apps/stock_table_mapper_app/stock_app.db",
            # Standard Google Drive patterns
            f"{home}/Google Drive/StockAnalyzer/stock_app.db",
            f"{home}/GoogleDrive/StockAnalyzer/stock_app.db",
            # Windows patterns
            f"{home}\\Google Drive\\StockAnalyzer\\stock_app.db",
            f"{home}\\GoogleDrive\\StockAnalyzer\\stock_app.db",
        ]
        
        import glob
        for pattern in google_drive_patterns:
            matches = glob.glob(pattern)
            if matches:
                possible_paths.extend(matches)
        
        # Add local fallback
        possible_paths.append("./stock_app.db")
        
        # Try each path
        for path in possible_paths:
            if os.path.exists(path):
                logger.info(f"Using database at: {path}")
                return path
        
        # If no existing database found, use local path for creation
        logger.warning("No existing database found. Using local path: ./stock_app.db")
        return "./stock_app.db"
    
    def load_config(self) -> Dict:
        """Load configuration from JSON file"""
        try:
            with open(self.config_path, 'r') as f:
                config = json.load(f)
            logger.info(f"Loaded configuration from {self.config_path}")
            return config
        except FileNotFoundError:
            logger.warning(f"Config file {self.config_path} not found. Using default settings.")
            # Default configuration
            return {
                "headline_generation": {
                    "z_score_threshold": 2.0,
                    "openai_model": "gpt-4o-mini",
                    "temperature": 0.1,
                    "max_tokens": 150
                },
                "gui_settings": {
                    "default_days_back": 365,
                    "color_coding_threshold": 2.0,
                    "medium_threshold_multiplier": 0.7
                },
                "data_settings": {
                    "historical_years": 3,
                    "rolling_window_days": 252,
                    "cache_hours": 1
                }
            }
        except Exception as e:
            logger.error(f"Error loading config: {e}. Using defaults.")
            return self.load_config()  # Returns default config
    
    def get_headline_threshold(self) -> float:
        """Get Z-score threshold for headline generation from config"""
        return self.config['headline_generation']['z_score_threshold']
    
    def get_gui_color_threshold(self) -> float:
        """Get Z-score threshold for GUI color coding from config"""
        return self.config['gui_settings']['color_coding_threshold']
        
    def add_to_watchlist(self, tickers: List[str]):
        """Add tickers to watchlist"""
        with sqlite3.connect(self.db.db_path) as conn:
            for ticker in tickers:
                try:
                    # Get company info
                    stock = yf.Ticker(ticker)
                    info = stock.info
                    company_name = info.get('longName', ticker)
                    
                    conn.execute('''
                        INSERT OR REPLACE INTO watchlist (ticker, company_name) 
                        VALUES (?, ?)
                    ''', (ticker.upper(), company_name))
                    
                    logger.info(f"Added {ticker} to watchlist")
                except Exception as e:
                    logger.error(f"Error adding {ticker} to watchlist: {e}")
            conn.commit()
    
    def get_watchlist(self) -> List[str]:
        """Get active tickers from watchlist"""
        with sqlite3.connect(self.db.db_path) as conn:
            cursor = conn.execute('SELECT ticker FROM watchlist WHERE is_active = 1')
            return [row[0] for row in cursor.fetchall()]
    
    def initial_data_load(self, ticker: str, years_back: int = None):
        """Initial bulk load of historical data for a ticker"""
        try:
            # Check if initial load already completed
            if self.is_initial_load_complete(ticker):
                logger.info(f"Initial load already completed for {ticker}")
                return True
            
            # Use config for historical years if not specified
            if years_back is None:
                years_back = self.config['data_settings']['historical_years']
            
            logger.info(f"Starting initial data load for {ticker} - {years_back} years of data")
            
            # Calculate date range
            end_date = datetime.now()
            start_date = end_date - timedelta(days=years_back * 365)
            
            # Fetch data from yfinance
            stock = yf.Ticker(ticker)
            hist = stock.history(start=start_date, end=end_date)
            
            if hist.empty:
                logger.warning(f"No data found for {ticker}")
                return False
            
            # Calculate daily returns
            hist['daily_return'] = hist['Close'].pct_change()
            
            # Calculate rolling Z-scores using config window
            window = self.config['data_settings']['rolling_window_days']
            # This ensures Z-scores are based on recent 1-year statistics for actionable signals
            hist['z_score'] = self.calculate_rolling_zscore(hist['daily_return'], window=window)
            
            # Prepare data for database insertion
            data_to_insert = []
            for date, row in hist.iterrows():
                data_to_insert.append((
                    ticker.upper(),
                    date.date(),
                    float(row['Open']) if not pd.isna(row['Open']) else None,
                    float(row['High']) if not pd.isna(row['High']) else None,
                    float(row['Low']) if not pd.isna(row['Low']) else None,
                    float(row['Close']) if not pd.isna(row['Close']) else None,
                    int(row['Volume']) if not pd.isna(row['Volume']) else None,
                    float(row['daily_return']) if not pd.isna(row['daily_return']) else None,
                    float(row['z_score']) if not pd.isna(row['z_score']) else None
                ))
            
            # Insert data into database
            with sqlite3.connect(self.db.db_path) as conn:
                conn.executemany('''
                    INSERT OR REPLACE INTO stock_data 
                    (ticker, date, open_price, high_price, low_price, close_price, 
                     volume, daily_return, z_score)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', data_to_insert)
                
                # Update cache metadata
                conn.execute('''
                    INSERT OR REPLACE INTO cache_metadata 
                    (ticker, last_updated, first_date, last_date, total_records, is_initial_load_complete)
                    VALUES (?, ?, ?, ?, ?, 1)
                ''', (
                    ticker.upper(),
                    datetime.now(),
                    hist.index[0].date(),
                    hist.index[-1].date(),
                    len(data_to_insert)
                ))
                
                conn.commit()
            
            logger.info(f"Initial load completed for {ticker}: {len(data_to_insert)} records")
            return True
            
        except Exception as e:
            logger.error(f"Error in initial data load for {ticker}: {e}")
            return False
    
    def daily_update(self, ticker: str):
        """Update data with latest trading day"""
        try:
            # Get last date in database
            with sqlite3.connect(self.db.db_path) as conn:
                cursor = conn.execute('''
                    SELECT MAX(date) FROM stock_data WHERE ticker = ?
                ''', (ticker.upper(),))
                result = cursor.fetchone()
                
                if result[0] is None:
                    logger.info(f"No existing data for {ticker}, running initial load")
                    return self.initial_data_load(ticker)
                
                last_date = datetime.strptime(result[0], '%Y-%m-%d').date()
            
            # Check if we need to update (skip weekends)
            today = datetime.now().date()
            if last_date >= today:
                logger.info(f"Data for {ticker} is up to date")
                return True
            
            # Fetch recent data
            start_date = last_date + timedelta(days=1)
            stock = yf.Ticker(ticker)
            hist = stock.history(start=start_date, end=today + timedelta(days=1))
            
            if hist.empty:
                logger.info(f"No new data available for {ticker}")
                return True
            
            # Get the last closing price from database for return calculation
            with sqlite3.connect(self.db.db_path) as conn:
                cursor = conn.execute('''
                    SELECT close_price FROM stock_data 
                    WHERE ticker = ? AND date = ?
                ''', (ticker.upper(), last_date))
                last_price_result = cursor.fetchone()
                last_close_price = last_price_result[0] if last_price_result else None
            
            # Get historical data for Z-score calculation (last year)
            hist_year = self.get_stock_data_from_db(ticker, days_back=365)
            if hist_year is not None and len(hist_year) > 0:
                # Use existing historical returns for mean/std
                returns_series = hist_year['daily_return'].dropna()
                mean_return = returns_series.mean()
                std_return = returns_series.std()
            else:
                # Fallback: use recent data for calculation
                recent_hist = stock.history(period="1y")
                recent_returns = recent_hist['Close'].pct_change().dropna()
                mean_return = recent_returns.mean()
                std_return = recent_returns.std()
            
            # Calculate returns manually using previous day's close
            if last_close_price is not None:
                # Create a series with last close price + new data for proper pct_change
                extended_closes = pd.concat([
                    pd.Series([last_close_price], index=[last_date]), 
                    hist['Close']
                ])
                returns = extended_closes.pct_change().iloc[1:]  # Skip the first NaN
                hist['daily_return'] = returns
            else:
                # Fallback if we can't get last price
                hist['daily_return'] = hist['Close'].pct_change()
            
            # Calculate Z-scores
            hist['z_score'] = (hist['daily_return'] - mean_return) / std_return
            
            # Insert new data
            data_to_insert = []
            for date, row in hist.iterrows():
                data_to_insert.append((
                    ticker.upper(),
                    date.date(),
                    float(row['Open']) if not pd.isna(row['Open']) else None,
                    float(row['High']) if not pd.isna(row['High']) else None,
                    float(row['Low']) if not pd.isna(row['Low']) else None,
                    float(row['Close']) if not pd.isna(row['Close']) else None,
                    int(row['Volume']) if not pd.isna(row['Volume']) else None,
                    float(row['daily_return']) if not pd.isna(row['daily_return']) else None,
                    float(row['z_score']) if not pd.isna(row['z_score']) else None
                ))
            
            with sqlite3.connect(self.db.db_path) as conn:
                conn.executemany('''
                    INSERT OR REPLACE INTO stock_data 
                    (ticker, date, open_price, high_price, low_price, close_price, 
                     volume, daily_return, z_score)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', data_to_insert)
                
                # Update metadata
                conn.execute('''
                    UPDATE cache_metadata 
                    SET last_updated = ?, last_date = ?, total_records = total_records + ?
                    WHERE ticker = ?
                ''', (datetime.now(), today, len(data_to_insert), ticker.upper()))
                
                conn.commit()
            
            logger.info(f"Daily update completed for {ticker}: {len(data_to_insert)} new records")
            return True
            
        except Exception as e:
            logger.error(f"Error in daily update for {ticker}: {e}")
            return False
    
    def calculate_rolling_zscore(self, returns: pd.Series, window: int = 252) -> pd.Series:
        """Calculate rolling Z-score for returns"""
        rolling_mean = returns.rolling(window=window, min_periods=window//2).mean()
        rolling_std = returns.rolling(window=window, min_periods=window//2).std()
        z_scores = (returns - rolling_mean) / rolling_std
        return z_scores
    
    def is_initial_load_complete(self, ticker: str) -> bool:
        """Check if initial load is complete for a ticker"""
        with sqlite3.connect(self.db.db_path) as conn:
            cursor = conn.execute('''
                SELECT is_initial_load_complete FROM cache_metadata 
                WHERE ticker = ?
            ''', (ticker.upper(),))
            result = cursor.fetchone()
            return result is not None and result[0] == 1
    
    def get_stock_data_from_db(self, ticker: str, days_back: int = 365) -> Optional[pd.DataFrame]:
        """Get stock data from database"""
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=days_back)
        
        with sqlite3.connect(self.db.db_path) as conn:
            query = '''
                SELECT date, open_price, high_price, low_price, close_price, 
                       volume, daily_return, z_score
                FROM stock_data 
                WHERE ticker = ? AND date >= ? AND date <= ?
                ORDER BY date
            '''
            df = pd.read_sql_query(query, conn, params=(ticker.upper(), start_date, end_date))
            
            if df.empty:
                return None
            
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            return df
    
    def get_stock_data_with_headlines(self, ticker: str, days_back: int = 365) -> Optional[pd.DataFrame]:
        """Get stock data with headlines for GUI display"""
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=days_back)
        
        with sqlite3.connect(self.db.db_path) as conn:
            query = '''
                SELECT s.date, s.daily_return, s.z_score, s.close_price,
                       COALESCE(n.headline, '') as headline
                FROM stock_data s
                LEFT JOIN news_headlines n ON s.ticker = n.ticker AND s.date = n.date
                WHERE s.ticker = ? AND s.date >= ? AND s.date <= ?
                ORDER BY s.date DESC
            '''
            df = pd.read_sql_query(query, conn, params=(ticker.upper(), start_date, end_date))
            return df if not df.empty else None
    
    def get_high_zscore_dates(self, ticker: str, threshold: float = None) -> pd.DataFrame:
        """Get dates where Z-score exceeds threshold"""
        if threshold is None:
            threshold = self.z_score_threshold
        
        with sqlite3.connect(self.db.db_path) as conn:
            query = '''
                SELECT s.date, s.daily_return, s.z_score, s.close_price,
                       COALESCE(n.headline, '') as headline
                FROM stock_data s
                LEFT JOIN news_headlines n ON s.ticker = n.ticker AND s.date = n.date
                WHERE s.ticker = ? AND ABS(s.z_score) >= ?
                ORDER BY s.date DESC
            '''
            df = pd.read_sql_query(query, conn, params=(ticker.upper(), threshold))
            return df
    
    def add_news_headline(self, ticker: str, date: str, headline: str, z_score_threshold: float):
        """Add news headline for a specific date"""
        with sqlite3.connect(self.db.db_path) as conn:
            conn.execute('''
                INSERT OR REPLACE INTO news_headlines 
                (ticker, date, headline, z_score_threshold)
                VALUES (?, ?, ?, ?)
            ''', (ticker.upper(), date, headline, z_score_threshold))
            conn.commit()
    
    def get_news_analysis_openai(self, ticker: str, return_pct: float, date: str) -> Optional[str]:
        """
        Query OpenAI API for news analysis of a stock's price movement.
        
        Args:
            ticker: Stock ticker symbol
            return_pct: Percentage return for the day
            date: Date in YYYY-MM-DD format
        
        Returns:
            News headline string or None if error
        """
        try:
            # Check if OpenAI API key is available
            api_key = os.getenv('OPENAI_API_KEY')
            if not api_key:
                logger.warning("OpenAI API key not found. Set OPENAI_API_KEY environment variable.")
                return None
            
            # Initialize OpenAI client
            client = OpenAI(api_key=api_key)
            
            # Get config settings
            config = self.config['headline_generation']
            
            # Create the query
            direction = "gained" if return_pct > 0 else "dropped"
            query = f"""
            On {date}, {ticker} stock {direction} {abs(return_pct):.2%} in a single trading day, which represents an unusual price movement.
            
            What is the news or event that moved the stock? 
            There can be many news and event, so give me the best answer.
            Format: Just return me one sentence without additional commentary.
            """
            
            # response = client.chat.completions.create(
            #     model=config['openai_model'],
            #     messages=[
            #         {"role": "system", "content": "You are a financial news analyst. Provide concise, factual headlines about stock price movements."},
            #         {"role": "user", "content": query}
            #     ],
            #     max_tokens=config['max_tokens'],
            #     temperature=config['temperature']
            # )

            client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
            response = client.responses.create(
                model=config['openai_model'],
                tools=[{"type": "web_search_preview", "search_context_size": "high",}],
                input=query
            )
            
            headline = response.output_text 
            logger.info(f"Generated headline for {ticker} on {date}: {headline[:50]}...")
            return headline
            
        except Exception as e:
            logger.error(f"Error querying OpenAI API for {ticker} on {date}: {e}")
            return None
    
    def generate_headlines_for_high_zscore_events(self, ticker: str = None, days_back: int = 365, 
                                                  force_regenerate: bool = False):
        """
        Generate headlines for high Z-score events using OpenAI
        
        Args:
            ticker: Specific ticker to process (None for all watchlist tickers)
            days_back: How many days back to check for events
            force_regenerate: Whether to regenerate existing headlines
        """
        try:
            # Get headline threshold from config (separate from GUI threshold)
            threshold = self.get_headline_threshold()
            
            # Get tickers to process
            if ticker:
                tickers = [ticker.upper()]
            else:
                tickers = self.get_watchlist()
            
            logger.info(f"Generating headlines for {len(tickers)} tickers with Z-score threshold {threshold}")
            
            total_generated = 0
            
            for tick in tickers:
                logger.info(f"Processing headlines for {tick}...")
                
                # Get high Z-score events for this ticker
                with sqlite3.connect(self.db.db_path) as conn:
                    if force_regenerate:
                        # Get all high Z-score events
                        query = '''
                            SELECT date, daily_return, z_score, close_price
                            FROM stock_data 
                            WHERE ticker = ? AND ABS(z_score) >= ? 
                            AND date >= date('now', '-{} days')
                            ORDER BY date DESC
                        '''.format(days_back)
                    else:
                        # Get events without headlines
                        query = '''
                            SELECT s.date, s.daily_return, s.z_score, s.close_price
                            FROM stock_data s
                            LEFT JOIN news_headlines n ON s.ticker = n.ticker AND s.date = n.date
                            WHERE s.ticker = ? AND ABS(s.z_score) >= ? 
                            AND s.date >= date('now', '-{} days')
                            AND (n.headline IS NULL OR n.headline = '')
                            ORDER BY s.date DESC
                        '''.format(days_back)
                    
                    events_df = pd.read_sql_query(query, conn, params=(tick, threshold))
                
                if events_df.empty:
                    logger.info(f"No high Z-score events found for {tick}")
                    continue
                
                logger.info(f"Found {len(events_df)} high Z-score events for {tick}")
                
                # Generate headlines for each event
                for _, row in events_df.iterrows():
                    date_str = row['date']
                    return_pct = row['daily_return']
                    z_score = row['z_score']
                    
                    logger.info(f"Generating headline for {tick} on {date_str} (Z-score: {z_score:.2f})")
                    
                    # Generate headline using OpenAI
                    headline = self.get_news_analysis_openai(tick, return_pct, date_str)
                    
                    if headline:
                        # Save headline to database
                        self.add_news_headline(tick, date_str, headline, threshold)
                        total_generated += 1
                        logger.info(f"Saved headline for {tick} on {date_str}")
                    else:
                        logger.warning(f"Failed to generate headline for {tick} on {date_str}")
            
            logger.info(f"Completed headline generation. Total headlines generated: {total_generated}")
            return total_generated
            
        except Exception as e:
            logger.error(f"Error in headline generation: {e}")
            return 0
    
    def load_watchlist_from_csv(self, csv_path: str) -> List[str]:
        """Load watchlist from CSV file with 'ticker' column"""
        try:
            df = pd.read_csv(csv_path)
            if 'ticker' not in df.columns:
                raise ValueError("CSV must have a 'ticker' column")
            
            # Clean and validate tickers
            tickers = df['ticker'].astype(str).str.strip().str.upper().tolist()
            tickers = [t for t in tickers if t and t != 'NAN']  # Remove empty/NaN values
            
            logger.info(f"Loaded {len(tickers)} tickers from {csv_path}")
            return tickers
            
        except Exception as e:
            logger.error(f"Error loading watchlist from CSV: {e}")
            raise
    
    def run_initial_setup(self, watchlist_tickers: Optional[List[str]] = None, csv_path: Optional[str] = None):
        """Run initial setup for watchlist tickers from list or CSV file"""
        logger.info("Starting initial setup...")
        
        # Determine watchlist source
        if csv_path:
            watchlist_tickers = self.load_watchlist_from_csv(csv_path)
        elif watchlist_tickers is None:
            raise ValueError("Must provide either watchlist_tickers list or csv_path")
        
        if not watchlist_tickers:
            raise ValueError("No valid tickers found")
        
        logger.info(f"Processing {len(watchlist_tickers)} tickers: {', '.join(watchlist_tickers)}")
        
        # Add tickers to watchlist
        self.add_to_watchlist(watchlist_tickers)
        
        # Run initial data load for each ticker
        for ticker in watchlist_tickers:
            logger.info(f"Processing {ticker}...")
            success = self.initial_data_load(ticker)
            if not success:
                logger.error(f"Failed to load initial data for {ticker}")
        
        logger.info("Initial setup completed")
    
    def fix_null_values(self, ticker: str = None):
        """Fix existing NULL/NaN values in daily_return and z_score columns"""
        try:
            # Get tickers to process
            if ticker:
                tickers = [ticker.upper()]
            else:
                tickers = self.get_watchlist()
            
            logger.info(f"Fixing NULL values for {len(tickers)} tickers")
            
            for tick in tickers:
                logger.info(f"Processing NULL fixes for {tick}")
                
                # Get all data for this ticker, ordered by date
                with sqlite3.connect(self.db.db_path) as conn:
                    query = '''
                        SELECT date, close_price, daily_return, z_score
                        FROM stock_data 
                        WHERE ticker = ?
                        ORDER BY date
                    '''
                    df = pd.read_sql_query(query, conn, params=(tick,))
                
                if df.empty:
                    logger.info(f"No data found for {tick}")
                    continue
                
                # Convert date column to datetime for proper sorting
                df['date'] = pd.to_datetime(df['date'])
                df = df.sort_values('date')
                
                # Recalculate daily returns
                df['daily_return_new'] = df['close_price'].pct_change()
                
                # Calculate rolling Z-scores using the same window as config
                window = self.config['data_settings']['rolling_window_days']
                returns_series = df['daily_return_new'].dropna()
                df['z_score_new'] = self.calculate_rolling_zscore(returns_series, window=window)
                
                # Find records that need updating (NULL or significantly different)
                updates_needed = []
                for idx, row in df.iterrows():
                    date_val = row['date'].date()
                    old_return = row['daily_return']
                    old_zscore = row['z_score']
                    new_return = row['daily_return_new']
                    new_zscore = row['z_score_new']
                    
                    # Check if we need to update this record
                    update_needed = False
                    
                    # Update if daily_return is NULL or NaN
                    if pd.isna(old_return) and not pd.isna(new_return):
                        update_needed = True
                    
                    # Update if z_score is NULL or NaN  
                    if pd.isna(old_zscore) and not pd.isna(new_zscore):
                        update_needed = True
                    
                    if update_needed:
                        updates_needed.append((
                            float(new_return) if not pd.isna(new_return) else None,
                            float(new_zscore) if not pd.isna(new_zscore) else None,
                            tick,
                            date_val
                        ))
                
                # Apply updates
                if updates_needed:
                    logger.info(f"Updating {len(updates_needed)} records for {tick}")
                    with sqlite3.connect(self.db.db_path) as conn:
                        conn.executemany('''
                            UPDATE stock_data 
                            SET daily_return = ?, z_score = ?
                            WHERE ticker = ? AND date = ?
                        ''', updates_needed)
                        conn.commit()
                    logger.info(f"Successfully updated {len(updates_needed)} records for {tick}")
                else:
                    logger.info(f"No NULL values found to fix for {tick}")
            
            logger.info("NULL value fixes completed")
            return True
            
        except Exception as e:
            logger.error(f"Error fixing NULL values: {e}")
            return False

    def run_daily_updates(self):
        """Run daily updates for all watchlist tickers"""
        watchlist = self.get_watchlist()
        logger.info(f"Running daily updates for {len(watchlist)} tickers")
        
        for ticker in watchlist:
            self.daily_update(ticker)
        
        logger.info("Daily updates completed")