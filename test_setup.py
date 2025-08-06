from database import StockDataManager

def test_initial_setup():
    """Test the initial setup with a small watchlist"""
    # Define your watchlist
    watchlist_tickers = ['AAPL', 'GOOGL', 'MSFT', 'TSLA']
    
    # Initialize the manager
    manager = StockDataManager(z_score_threshold=2.0)
    
    print("Starting initial setup...")
    manager.run_initial_setup(watchlist_tickers)
    
    # Test retrieving data
    for ticker in watchlist_tickers:
        print(f"\nTesting data retrieval for {ticker}:")
        
        # Get recent data
        data = manager.get_stock_data_from_db(ticker, days_back=30)
        if data is not None:
            print(f"  Records: {len(data)}")
            print(f"  Date range: {data.index[0].date()} to {data.index[-1].date()}")
        
        # Get high Z-score dates
        high_zscore = manager.get_high_zscore_dates(ticker, threshold=2.0)
        print(f"  High Z-score dates: {len(high_zscore)}")
        
        if len(high_zscore) > 0:
            print("  Top 3 highest Z-scores:")
            top_3 = high_zscore.head(3)
            for _, row in top_3.iterrows():
                print(f"    {row['date']}: Return={row['daily_return']:.2%}, Z-score={row['z_score']:.2f}")

if __name__ == "__main__":
    test_initial_setup()