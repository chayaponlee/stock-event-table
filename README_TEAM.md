# Stock Analyzer - Team Setup Guide

A desktop application for viewing stock analysis with Z-score calculations and AI-generated news headlines.

## 🚀 Quick Start (5 minutes)

### Step 1: Download the App
1. **Download**: Click the green "Code" button → "Download ZIP"
2. **Extract**: Unzip the folder to your desktop
3. **Open**: Navigate to the extracted folder

### Step 2: Install Python (if not already installed)
**Windows:**
1. Go to [python.org/downloads](https://python.org/downloads)
2. Download Python 3.9 or newer
3. **IMPORTANT**: Check "Add Python to PATH" during installation
4. Verify: Open Command Prompt, type `python --version`

**Mac:**
1. Go to [python.org/downloads](https://python.org/downloads) 
2. Download Python 3.9 or newer, or use Homebrew: `brew install python`
3. Verify: Open Terminal, type `python3 --version`

### Step 3: Install Dependencies
**Windows (Command Prompt):**
```cmd
cd path\to\stock_analyzer_folder
pip install pandas yfinance numpy openai python-dotenv
```

**Mac (Terminal):**
```bash
cd path/to/stock_analyzer_folder
pip3 install pandas yfinance numpy openai python-dotenv
```

### Step 4: Run the App
**Windows:**
```cmd
python gui_app_readonly.py
```

**Mac:**
```bash
python3 gui_app_readonly.py
```

## 📱 Using the App

### First Time Setup
1. **Auto-Connect**: Click "Auto-Detect" to find the shared database
2. **Manual Connect**: If auto-detect fails, click "Browse Database" and select the shared `stock_app.db` file
3. **Success**: You should see "✓ Connected" in green

### Analyzing Stocks
1. **Enter Ticker**: Type any stock symbol (e.g., "AAPL", "GOOGL")
2. **Adjust Settings**:
   - **Days Back**: How far back to show data (default: 365)
   - **Color Threshold**: Sensitivity for highlighting unusual moves (default: 2.0)
   - **High Z-Scores Only**: Check to filter only extreme events
3. **Click "View Stock"**: See the analysis table

### Understanding the Data
- **🔴 Red rows**: High Z-score events (very unusual price moves)
- **🟡 Yellow rows**: Medium Z-score events (somewhat unusual)
- **White rows**: Normal trading days
- **News Headlines**: Hover over long headlines to see full text
- **Z-Score**: Higher absolute values = more unusual moves

## 🔧 Troubleshooting

### "Python not found" Error
- **Windows**: Reinstall Python and check "Add to PATH"
- **Mac**: Try `python3` instead of `python`

### "No module named 'pandas'" Error
```bash
pip install pandas yfinance numpy openai python-dotenv
# or on Mac:
pip3 install pandas yfinance numpy openai python-dotenv
```

### "No database connected" Error
1. Make sure you have access to the shared Google Drive folder
2. Try "Auto-Detect" first
3. If that fails, use "Browse Database" to manually find `stock_app.db`
4. Contact your admin if you don't have database access

### App Won't Start
1. Check that you're in the correct folder
2. Make sure all files are extracted from the ZIP
3. Try running from command line to see error messages

### "No data found for ticker" Error
- The stock might not be in our database
- Try a ticker from the "Available Stocks" list on the right
- Contact your admin to request new stocks

## 📊 Available Features

### Search & Filter
- **Any ticker** in the database
- **Custom date ranges** (days back)
- **Adjustable sensitivity** (color threshold)
- **High Z-score filtering**

### Data Display
- **Daily returns** with percentage changes
- **Z-score calculations** showing unusual moves
- **Color-coded highlighting**
- **AI-generated news headlines**
- **Hover tooltips** for long text

### Smart Detection
- **Auto-finds database** in Google Drive
- **Remembers last connection**
- **Cross-platform compatibility**

## ❓ Need Help?

### For Database Issues
- Contact your database administrator
- Check your Google Drive access
- Verify you have the latest database file

### For Technical Issues
- Make sure Python 3.9+ is installed
- Verify all dependencies are installed
- Try running from command line for error details

### For New Stock Requests
- Contact your database administrator
- Provide the ticker symbols you need

---

## 🛠️ For Developers

### File Structure
- `gui_app_readonly.py` - Main application (read-only)
- `database.py` - Database management
- `config.json` - Configuration settings
- `stock_app.db` - SQLite database (if included)

### Requirements
- Python 3.9+
- pandas >= 1.5.0
- yfinance >= 0.2.0
- numpy >= 1.24.0
- openai >= 1.0.0
- python-dotenv

### Database Schema
- **stock_data**: Historical prices and Z-scores
- **news_headlines**: AI-generated headlines
- **watchlist**: Available tickers
- **cache_metadata**: Update tracking

---

**Version**: 1.0  
**Last Updated**: January 2025  
**Support**: Contact your team administrator