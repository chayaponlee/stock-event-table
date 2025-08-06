import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pandas as pd
from datetime import datetime, timedelta
import os
import json
from database import StockDataManager

class StockAnalyzerReadOnlyGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Stock Analysis Viewer (Read-Only)")
        self.root.geometry("1400x750")
        
        # Initialize with custom database path
        self.custom_db_path = None
        self.manager = None
        
        self.setup_gui()
        self.load_saved_path()
    
    def setup_gui(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(3, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="Stock Z-Score Analysis (View Only)", 
                               font=('Arial', 16, 'bold'))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 10))
        
        # Database path section
        db_frame = ttk.LabelFrame(main_frame, text="Database Connection", padding="10")
        db_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        db_frame.columnconfigure(1, weight=1)
        
        ttk.Label(db_frame, text="Database Path:").grid(row=0, column=0, sticky=tk.W)
        self.db_path_var = tk.StringVar()
        db_path_entry = ttk.Entry(db_frame, textvariable=self.db_path_var, width=80, state='readonly')
        db_path_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 10))
        
        browse_btn = ttk.Button(db_frame, text="Browse Database", command=self.browse_database)
        browse_btn.grid(row=0, column=2, padx=(5, 0))
        
        auto_detect_btn = ttk.Button(db_frame, text="Auto-Detect", command=self.auto_detect_database)
        auto_detect_btn.grid(row=0, column=3, padx=(5, 0))
        
        connect_btn = ttk.Button(db_frame, text="Connect", command=self.connect_database)
        connect_btn.grid(row=0, column=4, padx=(5, 0))
        
        # Status for database connection (Fixed: store both StringVar and Label)
        self.db_status_var = tk.StringVar(value="No database connected")
        self.db_status_label = ttk.Label(db_frame, textvariable=self.db_status_var, font=('Arial', 9))
        self.db_status_label.grid(row=1, column=0, columnspan=5, sticky=tk.W, pady=(5, 0))
        
        # Search section
        search_frame = ttk.LabelFrame(main_frame, text="Stock Search", padding="10")
        search_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        search_frame.columnconfigure(1, weight=1)
        
        # Ticker input
        ttk.Label(search_frame, text="Stock Ticker:").grid(row=0, column=0, sticky=tk.W)
        self.ticker_var = tk.StringVar()
        ticker_entry = ttk.Entry(search_frame, textvariable=self.ticker_var, width=10)
        ticker_entry.grid(row=0, column=1, sticky=tk.W, padx=(10, 0))
        
        # Search button
        search_btn = ttk.Button(search_frame, text="View Stock", command=self.search_stock)
        search_btn.grid(row=0, column=2, padx=(10, 0))
        
        # Days back input
        ttk.Label(search_frame, text="Days Back:").grid(row=0, column=3, sticky=tk.W, padx=(20, 0))
        self.days_var = tk.StringVar(value="365")
        days_entry = ttk.Entry(search_frame, textvariable=self.days_var, width=8)
        days_entry.grid(row=0, column=4, sticky=tk.W, padx=(10, 0))
        
        # Color threshold input
        ttk.Label(search_frame, text="Color Threshold:").grid(row=0, column=5, sticky=tk.W, padx=(20, 0))
        self.color_threshold_var = tk.StringVar(value="2.0")
        threshold_entry = ttk.Entry(search_frame, textvariable=self.color_threshold_var, width=6)
        threshold_entry.grid(row=0, column=6, sticky=tk.W, padx=(10, 0))
        
        # Show high Z-scores only checkbox
        self.high_zscore_var = tk.BooleanVar()
        high_zscore_cb = ttk.Checkbutton(search_frame, text="Show High Z-Scores Only", 
                                        variable=self.high_zscore_var)
        high_zscore_cb.grid(row=1, column=0, columnspan=3, sticky=tk.W, pady=(10, 0))
        
        # Color threshold info
        threshold_info = ttk.Label(search_frame, text="(Color coding only - does not affect headlines)", 
                                  font=('Arial', 8), foreground='gray')
        threshold_info.grid(row=1, column=3, columnspan=4, sticky=tk.W, padx=(20, 0), pady=(10, 0))
        
        # Info panel
        info_frame = ttk.LabelFrame(main_frame, text="Information", padding="10")
        info_frame.grid(row=2, column=2, sticky=(tk.W, tk.E, tk.N), pady=(0, 10), padx=(10, 0))
        
        # Watchlist display
        ttk.Label(info_frame, text="Available Stocks:", font=('Arial', 9, 'bold')).grid(row=0, column=0, sticky=tk.W)
        self.watchlist_text = tk.Text(info_frame, height=6, width=20, font=('Arial', 8))
        self.watchlist_text.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        # Configuration display
        ttk.Label(info_frame, text="Configuration:", font=('Arial', 9, 'bold')).grid(row=2, column=0, sticky=tk.W, pady=(10, 5))
        self.config_text = tk.Text(info_frame, height=4, width=20, font=('Arial', 8))
        self.config_text.grid(row=3, column=0, sticky=(tk.W, tk.E))
        
        # Results table
        results_frame = ttk.LabelFrame(main_frame, text="Stock Data", padding="10")
        results_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S))
        results_frame.columnconfigure(0, weight=1)
        results_frame.rowconfigure(0, weight=1)
        
        # Create Treeview for results
        columns = ('Date', 'Daily Return', 'Z-Score', 'Close Price', 'News Headline')
        self.tree = ttk.Treeview(results_frame, columns=columns, show='headings', height=15)
        
        # Define column headings and widths
        self.tree.heading('Date', text='Date')
        self.tree.heading('Daily Return', text='Daily Return (%)')
        self.tree.heading('Z-Score', text='Z-Score')
        self.tree.heading('Close Price', text='Close Price ($)')
        self.tree.heading('News Headline', text='News Headline')
        
        self.tree.column('Date', width=100, anchor='center')
        self.tree.column('Daily Return', width=120, anchor='center')
        self.tree.column('Z-Score', width=100, anchor='center')
        self.tree.column('Close Price', width=120, anchor='center')
        self.tree.column('News Headline', width=600, anchor='w')
        
        # Add scrollbars
        v_scrollbar = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=self.tree.yview)
        h_scrollbar = ttk.Scrollbar(results_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Grid the tree and scrollbars
        self.tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        v_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        h_scrollbar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        # Status bar
        self.status_var = tk.StringVar(value="Please connect to database first")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(10, 0))
        
        # Bind Enter key to search
        ticker_entry.bind('<Return>', lambda event: self.search_stock())
        
        # Add tooltip functionality
        self.setup_tooltip()
    
    def load_saved_path(self):
        """Load previously saved database path"""
        try:
            if os.path.exists('readonly_config.json'):
                with open('readonly_config.json', 'r') as f:
                    config = json.load(f)
                    saved_path = config.get('database_path', '')
                    if saved_path and os.path.exists(saved_path):
                        self.db_path_var.set(saved_path)
                        self.connect_database()
                        return
        except Exception as e:
            print(f"Error loading saved path: {e}")
        
        # If no saved path, try auto-detect
        self.auto_detect_database()
    
    def save_path(self, path):
        """Save database path for next session"""
        try:
            config = {'database_path': path}
            with open('readonly_config.json', 'w') as f:
                json.dump(config, f)
        except Exception as e:
            print(f"Error saving path: {e}")
    
    def browse_database(self):
        """Browse for database file"""
        file_path = filedialog.askopenfilename(
            title="Select Stock Database",
            filetypes=[("Database files", "*.db"), ("All files", "*.*")],
            defaultextension=".db"
        )
        
        if file_path:
            self.db_path_var.set(file_path)
            self.connect_database()
    
    def auto_detect_database(self):
        """Auto-detect database using the same logic as main app"""
        try:
            # Create a temporary StockDataManager to use its path detection
            temp_manager = StockDataManager()
            detected_path = temp_manager.db.db_path
            
            if os.path.exists(detected_path):
                self.db_path_var.set(detected_path)
                self.connect_database()
            else:
                self.db_status_var.set("No database found. Please browse manually.")
                self.update_status_color('red')
        except Exception as e:
            self.db_status_var.set(f"Auto-detect failed: {str(e)}")
            self.update_status_color('red')
    
    def update_status_color(self, color):
        """Update the status label color"""
        self.db_status_label.configure(foreground=color)
    
    def connect_database(self):
        """Connect to the selected database"""
        db_path = self.db_path_var.get().strip()
        if not db_path:
            messagebox.showwarning("Warning", "Please select a database file")
            return
        
        if not os.path.exists(db_path):
            messagebox.showerror("Error", f"Database file not found: {db_path}")
            return
        
        try:
            # Initialize manager with custom path
            self.manager = StockDataManager(db_path=db_path)
            
            # Test connection by trying to get watchlist
            watchlist = self.manager.get_watchlist()
            
            self.db_status_var.set(f"✓ Connected: {len(watchlist)} stocks available")
            self.update_status_color('green')
            self.status_var.set("Database connected successfully. Enter a ticker to view data.")
            
            # Save this path for next time
            self.save_path(db_path)
            
            # Update info displays
            self.update_info_displays()
            
        except Exception as e:
            self.db_status_var.set(f"✗ Connection failed: {str(e)}")
            self.update_status_color('red')
            messagebox.showerror("Database Error", f"Failed to connect to database:\n{str(e)}")
    
    def setup_tooltip(self):
        """Setup tooltip functionality for the treeview"""
        self.tooltip = None
        self.tree.bind('<Motion>', self.on_tree_motion)
        self.tree.bind('<Leave>', self.hide_tooltip)
    
    def on_tree_motion(self, event):
        """Handle mouse motion over treeview"""
        item = self.tree.identify('item', event.x, event.y)
        column = self.tree.identify('column', event.x, event.y)
        
        # Only show tooltip for the News Headline column
        if item and column == '#5':
            values = self.tree.item(item, 'values')
            if len(values) >= 5 and values[4] and values[4] != "No headline available":
                headline = values[4]
                if len(headline) > 80:
                    self.show_tooltip(event, headline)
                else:
                    self.hide_tooltip()
            else:
                self.hide_tooltip()
        else:
            self.hide_tooltip()
    
    def show_tooltip(self, event, text):
        """Show tooltip with full headline text"""
        if self.tooltip:
            self.hide_tooltip()
        
        x = self.root.winfo_rootx() + event.x + 10
        y = self.root.winfo_rooty() + event.y + 10
        
        self.tooltip = tk.Toplevel(self.root)
        self.tooltip.wm_overrideredirect(True)
        self.tooltip.wm_geometry(f"+{x}+{y}")
        
        # Wrap text for long headlines
        wrapped_text = self.wrap_text(text, 100)
        
        label = tk.Label(self.tooltip, text=wrapped_text, 
                        background="lightyellow", 
                        foreground="black",
                        font=('Arial', 12, 'bold'),
                        padx=15, pady=8,
                        justify=tk.LEFT,
                        wraplength=900)
        label.pack()
    
    def hide_tooltip(self, event=None):
        """Hide the tooltip"""
        if self.tooltip:
            self.tooltip.destroy()
            self.tooltip = None
    
    def wrap_text(self, text, width):
        """Wrap text to specified width"""
        import textwrap
        return '\n'.join(textwrap.wrap(text, width=width))
    
    def update_info_displays(self):
        """Update the information displays"""
        if not self.manager:
            return
        
        # Update watchlist
        try:
            watchlist = self.manager.get_watchlist()
            self.watchlist_text.delete(1.0, tk.END)
            if watchlist:
                self.watchlist_text.insert(tk.END, '\n'.join(sorted(watchlist)))
            else:
                self.watchlist_text.insert(tk.END, "No stocks available.")
        except Exception as e:
            self.watchlist_text.delete(1.0, tk.END)
            self.watchlist_text.insert(tk.END, f"Error: {str(e)}")
        
        # Update configuration info
        try:
            config = self.manager.config
            config_info = f"Headline Threshold: {config['headline_generation']['z_score_threshold']}\n"
            config_info += f"Color Threshold: {config['gui_settings']['color_coding_threshold']}\n"
            config_info += f"Data Years: {config['data_settings']['historical_years']}"
            
            self.config_text.delete(1.0, tk.END)
            self.config_text.insert(tk.END, config_info)
        except Exception:
            self.config_text.delete(1.0, tk.END)
            self.config_text.insert(tk.END, "Config not available")
    
    def search_stock(self):
        """Search and display stock data"""
        if not self.manager:
            messagebox.showwarning("Warning", "Please connect to database first")
            return
        
        ticker = self.ticker_var.get().strip().upper()
        if not ticker:
            messagebox.showwarning("Warning", "Please enter a stock ticker")
            return
        
        try:
            days_back = int(self.days_var.get())
            user_color_threshold = float(self.color_threshold_var.get())
        except ValueError:
            messagebox.showerror("Error", "Please enter valid numbers for days and color threshold")
            return
        
        self.status_var.set(f"Loading data for {ticker}...")
        self.root.update()
        
        # Clear existing data
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        try:
            if self.high_zscore_var.get():
                # Show only high Z-score dates using user's color threshold
                data = self.manager.get_high_zscore_dates(ticker, user_color_threshold)
                if data is None or len(data) == 0:
                    self.status_var.set(f"No high Z-score data found for {ticker} (threshold: {user_color_threshold})")
                    return
            else:
                # Show all data with headlines
                data = self.manager.get_stock_data_with_headlines(ticker, days_back)
                if data is None or len(data) == 0:
                    self.status_var.set(f"No data found for {ticker}")
                    messagebox.showinfo("Info", f"No data found for {ticker}.")
                    return
            
            # Populate the tree
            for _, row in data.iterrows():
                # Format the data
                date_str = row['date']
                return_pct = f"{row['daily_return']:.2%}" if pd.notna(row['daily_return']) else "N/A"
                zscore_str = f"{row['z_score']:.2f}" if pd.notna(row['z_score']) else "N/A"
                price_str = f"${row['close_price']:.2f}" if pd.notna(row['close_price']) else "N/A"
                headline = row['headline'] if row['headline'] else "No headline available"
                
                # Color code based on user's color threshold
                tags = ()
                if pd.notna(row['z_score']):
                    # Use user's threshold instead of config threshold
                    medium_multiplier = 0.7  # Fixed multiplier for medium threshold
                    
                    if abs(row['z_score']) >= user_color_threshold:
                        tags = ('high_zscore',)
                    elif abs(row['z_score']) >= user_color_threshold * medium_multiplier:
                        tags = ('medium_zscore',)
                
                self.tree.insert('', tk.END, values=(date_str, return_pct, zscore_str, price_str, headline), tags=tags)
            
            # Configure tags for color coding
            self.tree.tag_configure('high_zscore', background='#ffcccc', foreground='black')
            self.tree.tag_configure('medium_zscore', background='#ffffcc', foreground='black')
            
            self.status_var.set(f"Loaded {len(data)} records for {ticker} (Color threshold: {user_color_threshold})")
            
        except Exception as e:
            messagebox.showerror("Error", f"Error loading data for {ticker}: {str(e)}")
            self.status_var.set("Error loading data")

def main():
    root = tk.Tk()
    app = StockAnalyzerReadOnlyGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()