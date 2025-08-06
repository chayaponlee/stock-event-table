import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import pandas as pd
from datetime import datetime, timedelta
import threading
import os
from database import StockDataManager

class StockAnalyzerGUI:
    def __init__(self, root): 
        self.root = root
        self.root.title("Stock Table Mapper - Z-Score Analysis")
        self.root.geometry("1400x700")  # Wider window for better headline display
        
        # Initialize the data manager
        self.manager = StockDataManager()
        
        # Default watchlist for initial setup
        self.default_watchlist = ['AAPL', 'GOOGL', 'MSFT', 'TSLA', 'NVDA']
        self.csv_watchlist_path = None
        
        self.setup_gui()
    
    def setup_gui(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="Stock Z-Score Analysis", 
                               font=('Arial', 16, 'bold'))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Input section
        input_frame = ttk.LabelFrame(main_frame, text="Stock Analysis", padding="10")
        input_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        input_frame.columnconfigure(1, weight=1)
        
        # Ticker input
        ttk.Label(input_frame, text="Stock Ticker:").grid(row=0, column=0, sticky=tk.W)
        self.ticker_var = tk.StringVar()
        ticker_entry = ttk.Entry(input_frame, textvariable=self.ticker_var, width=10)
        ticker_entry.grid(row=0, column=1, sticky=tk.W, padx=(10, 0))
        
        # Search button
        search_btn = ttk.Button(input_frame, text="Analyze Stock", command=self.search_stock)
        search_btn.grid(row=0, column=2, padx=(10, 0))
        
        # Days back input
        ttk.Label(input_frame, text="Days Back:").grid(row=0, column=3, sticky=tk.W, padx=(20, 0))
        self.days_var = tk.StringVar(value="365")
        days_entry = ttk.Entry(input_frame, textvariable=self.days_var, width=8)
        days_entry.grid(row=0, column=4, sticky=tk.W, padx=(10, 0))
        
        # Z-score threshold
        ttk.Label(input_frame, text="Z-Score Threshold:").grid(row=1, column=0, sticky=tk.W, pady=(10, 0))
        self.threshold_var = tk.StringVar(value="2.0")
        threshold_entry = ttk.Entry(input_frame, textvariable=self.threshold_var, width=8)
        threshold_entry.grid(row=1, column=1, sticky=tk.W, padx=(10, 0), pady=(10, 0))
        
        # Show high Z-scores only checkbox
        self.high_zscore_var = tk.BooleanVar()
        high_zscore_cb = ttk.Checkbutton(input_frame, text="Show High Z-Scores Only", 
                                        variable=self.high_zscore_var)
        high_zscore_cb.grid(row=1, column=2, columnspan=2, sticky=tk.W, padx=(10, 0), pady=(10, 0))
        
        # Control buttons
        control_frame = ttk.LabelFrame(main_frame, text="Database Management", padding="10")
        control_frame.grid(row=1, column=3, sticky=(tk.W, tk.E, tk.N), pady=(0, 10), padx=(10, 0))
        
        # CSV Watchlist selection
        csv_btn = ttk.Button(control_frame, text="Load CSV Watchlist", command=self.select_csv_watchlist)
        csv_btn.grid(row=0, column=0, pady=(0, 5), sticky=(tk.W, tk.E))
        
        self.csv_status_var = tk.StringVar(value="Using default watchlist")
        csv_status_label = ttk.Label(control_frame, textvariable=self.csv_status_var, 
                                    font=('Arial', 8), wraplength=150)
        csv_status_label.grid(row=1, column=0, pady=(0, 10), sticky=(tk.W, tk.E))
        
        # Initial Setup button
        setup_btn = ttk.Button(control_frame, text="Initial Setup", 
                              command=self.run_initial_setup, style='Accent.TButton')
        setup_btn.grid(row=2, column=0, pady=(0, 10), sticky=(tk.W, tk.E))
        
        # Update button
        update_btn = ttk.Button(control_frame, text="Daily Update", command=self.run_daily_update)
        update_btn.grid(row=3, column=0, pady=(0, 10), sticky=(tk.W, tk.E))
        
        # Generate Headlines button
        headlines_btn = ttk.Button(control_frame, text="Generate Headlines", command=self.run_headline_generation)
        headlines_btn.grid(row=4, column=0, pady=(0, 10), sticky=(tk.W, tk.E))
        
        # Watchlist display
        ttk.Label(control_frame, text="Current Watchlist:", font=('Arial', 9, 'bold')).grid(row=5, column=0, sticky=tk.W, pady=(10, 5))
        self.watchlist_text = tk.Text(control_frame, height=6, width=15, font=('Arial', 8))
        self.watchlist_text.grid(row=6, column=0, sticky=(tk.W, tk.E))
        
        # Results table
        results_frame = ttk.LabelFrame(main_frame, text="Stock Data", padding="10")
        results_frame.grid(row=2, column=0, columnspan=4, sticky=(tk.W, tk.E, tk.N, tk.S))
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
        self.tree.column('News Headline', width=600, anchor='w')  # Wider column for headlines
        
        # Add scrollbars
        v_scrollbar = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=self.tree.yview)
        h_scrollbar = ttk.Scrollbar(results_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Grid the tree and scrollbars
        self.tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        v_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        h_scrollbar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.grid(row=3, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(10, 0))
        
        # Initialize watchlist display
        self.update_watchlist_display()
        
        # Bind Enter key to search
        ticker_entry.bind('<Return>', lambda event: self.search_stock())
        
        # Add tooltip functionality for headlines
        self.setup_tooltip()
    
    def select_csv_watchlist(self):
        """Select CSV file for watchlist"""
        file_path = filedialog.askopenfilename(
            title="Select Watchlist CSV",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            defaultextension=".csv"
        )
        
        if file_path:
            try:
                # Validate CSV format
                df = pd.read_csv(file_path)
                if 'ticker' not in df.columns:
                    messagebox.showerror("Error", "CSV must have a 'ticker' column")
                    return
                
                tickers = df['ticker'].astype(str).str.strip().str.upper().tolist()
                tickers = [t for t in tickers if t and t != 'NAN']
                
                if not tickers:
                    messagebox.showerror("Error", "No valid tickers found in CSV")
                    return
                
                self.csv_watchlist_path = file_path
                filename = os.path.basename(file_path)
                self.csv_status_var.set(f"Using: {filename}\n({len(tickers)} tickers)")
                
                messagebox.showinfo("Success", f"Loaded {len(tickers)} tickers from {filename}")
                
            except Exception as e:
                messagebox.showerror("Error", f"Error reading CSV file: {str(e)}")
                self.csv_watchlist_path = None
                self.csv_status_var.set("Using default watchlist")
    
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
        if item and column == '#5':  # Column #5 is News Headline
            values = self.tree.item(item, 'values')
            if len(values) >= 5 and values[4] and values[4] != "No headline available":
                headline = values[4]
                # Show tooltip if headline is long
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
        wrapped_text = self.wrap_text(text, 100)  # Wrap at 100 characters
        
        label = tk.Label(self.tooltip, text=wrapped_text, 
                        background="lightyellow", 
                        foreground="black",
                        font=('Arial', 12, 'bold'),  # Bigger and bold font
                        padx=15, pady=8,
                        justify=tk.LEFT,
                        wraplength=900)  # Slightly wider wrap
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
    
    def update_watchlist_display(self):
        """Update the watchlist display"""
        try:
            watchlist = self.manager.get_watchlist()
            self.watchlist_text.delete(1.0, tk.END)
            if watchlist:
                self.watchlist_text.insert(tk.END, '\n'.join(watchlist))
            else:
                self.watchlist_text.insert(tk.END, "No watchlist found.\nRun Initial Setup first.")
        except Exception as e:
            self.watchlist_text.delete(1.0, tk.END)
            self.watchlist_text.insert(tk.END, f"Error: {str(e)}")
    
    def search_stock(self):
        """Search and display stock data"""
        ticker = self.ticker_var.get().strip().upper()
        if not ticker:
            messagebox.showwarning("Warning", "Please enter a stock ticker")
            return
        
        try:
            days_back = int(self.days_var.get())
            threshold = float(self.threshold_var.get())
        except ValueError:
            messagebox.showerror("Error", "Please enter valid numbers for days and threshold")
            return
        
        self.status_var.set(f"Loading data for {ticker}...")
        self.root.update()
        
        # Clear existing data
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        try:
            if self.high_zscore_var.get():
                # Show only high Z-score dates
                data = self.manager.get_high_zscore_dates(ticker, threshold)
                if data is None or len(data) == 0:
                    self.status_var.set(f"No high Z-score data found for {ticker}")
                    return
            else:
                # Show all data with headlines
                data = self.manager.get_stock_data_with_headlines(ticker, days_back)
                if data is None or len(data) == 0:
                    self.status_var.set(f"No data found for {ticker}")
                    messagebox.showinfo("Info", f"No data found for {ticker}. You may need to run Initial Setup first.")
                    return
            
            # Populate the tree
            for _, row in data.iterrows():
                # Format the data
                date_str = row['date']
                return_pct = f"{row['daily_return']:.2%}" if pd.notna(row['daily_return']) else "N/A"
                zscore_str = f"{row['z_score']:.2f}" if pd.notna(row['z_score']) else "N/A"
                price_str = f"${row['close_price']:.2f}" if pd.notna(row['close_price']) else "N/A"
                headline = row['headline'] if row['headline'] else "No headline available"
                
                # Color code based on GUI threshold (separate from headline threshold)
                tags = ()
                if pd.notna(row['z_score']):
                    gui_threshold = self.manager.get_gui_color_threshold()
                    medium_multiplier = self.manager.config['gui_settings']['medium_threshold_multiplier']
                    
                    if abs(row['z_score']) >= gui_threshold:
                        tags = ('high_zscore',)
                    elif abs(row['z_score']) >= gui_threshold * medium_multiplier:
                        tags = ('medium_zscore',)
                
                self.tree.insert('', tk.END, values=(date_str, return_pct, zscore_str, price_str, headline), tags=tags)
            
            # Configure tags for color coding
            self.tree.tag_configure('high_zscore', background='#ffcccc', foreground='black')  # Light red with black text
            self.tree.tag_configure('medium_zscore', background='#ffffcc', foreground='black')  # Light yellow with black text
            
            self.status_var.set(f"Loaded {len(data)} records for {ticker}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Error loading data for {ticker}: {str(e)}")
            self.status_var.set("Error loading data")
    
    def run_initial_setup(self):
        """Run initial setup in a separate thread"""
        # Determine watchlist source
        if self.csv_watchlist_path:
            try:
                # Load tickers from CSV to show in confirmation
                tickers = self.manager.load_watchlist_from_csv(self.csv_watchlist_path)
                source_text = f"CSV file: {os.path.basename(self.csv_watchlist_path)}\nTickers: {', '.join(tickers[:5])}" + \
                             (f" and {len(tickers)-5} more" if len(tickers) > 5 else "")
            except Exception as e:
                messagebox.showerror("Error", f"Error reading CSV file: {str(e)}")
                return
        else:
            tickers = self.default_watchlist
            source_text = f"Default watchlist: {', '.join(tickers)}"
        
        if messagebox.askyesno("Confirm Initial Setup", 
                              f"Run initial setup for:\n{source_text}\n\n"
                              f"This will download 3 years of data for {len(tickers)} tickers "
                              f"and may take several minutes."):
            
            self.status_var.set("Running initial setup...")
            
            def setup_thread():
                try:
                    if self.csv_watchlist_path:
                        self.manager.run_initial_setup(csv_path=self.csv_watchlist_path)
                    else:
                        self.manager.run_initial_setup(watchlist_tickers=self.default_watchlist)
                    self.root.after(0, lambda: self.setup_complete())
                except Exception as e:
                    self.root.after(0, lambda: self.setup_error(str(e)))
            
            thread = threading.Thread(target=setup_thread)
            thread.daemon = True
            thread.start()
    
    def setup_complete(self):
        """Called when initial setup is complete"""
        self.status_var.set("Initial setup completed successfully")
        self.update_watchlist_display()
        messagebox.showinfo("Success", "Initial setup completed successfully!")
    
    def setup_error(self, error_msg):
        """Called when initial setup encounters an error"""
        self.status_var.set("Initial setup failed")
        messagebox.showerror("Error", f"Initial setup failed: {error_msg}")
    
    def run_daily_update(self):
        """Run daily update in a separate thread"""
        if messagebox.askyesno("Confirm", "Run daily update for all watchlist stocks?"):
            
            self.status_var.set("Running daily update...")
            
            def update_thread():
                try:
                    self.manager.run_daily_updates()
                    self.root.after(0, lambda: self.update_complete())
                except Exception as e:
                    self.root.after(0, lambda: self.update_error(str(e)))
            
            thread = threading.Thread(target=update_thread)
            thread.daemon = True
            thread.start()
    
    def update_complete(self):
        """Called when daily update is complete"""
        self.status_var.set("Daily update completed successfully")
        messagebox.showinfo("Success", "Daily update completed successfully!")
    
    def update_error(self, error_msg):
        """Called when daily update encounters an error"""
        self.status_var.set("Daily update failed")
        messagebox.showerror("Error", f"Daily update failed: {error_msg}")
    
    def run_headline_generation(self):
        """Run headline generation in a separate thread"""
        # Check if OpenAI API key is set
        if not os.getenv('OPENAI_API_KEY'):
            messagebox.showerror("Error", 
                               "OpenAI API key not found.\n"
                               "Please set the OPENAI_API_KEY environment variable.")
            return
        
        # Show configuration info
        headline_threshold = self.manager.get_headline_threshold()
        gui_threshold = self.manager.get_gui_color_threshold()
        
        if messagebox.askyesno("Confirm Headline Generation", 
                              f"Generate headlines for high Z-score events?\n\n"
                              f"Headline generation threshold: {headline_threshold}\n"
                              f"GUI color coding threshold: {gui_threshold}\n\n"
                              f"This will use OpenAI API and may incur costs.\n"
                              f"Only events without existing headlines will be processed."):
            
            self.status_var.set("Generating headlines...")
            
            def headline_thread():
                try:
                    total = self.manager.generate_headlines_for_high_zscore_events()
                    self.root.after(0, lambda: self.headline_complete(total))
                except Exception as e:
                    self.root.after(0, lambda: self.headline_error(str(e)))
            
            thread = threading.Thread(target=headline_thread)
            thread.daemon = True
            thread.start()
    
    def headline_complete(self, total_generated):
        """Called when headline generation is complete"""
        self.status_var.set(f"Headline generation completed: {total_generated} headlines generated")
        messagebox.showinfo("Success", 
                           f"Headline generation completed!\n"
                           f"Generated {total_generated} new headlines.")
    
    def headline_error(self, error_msg):
        """Called when headline generation encounters an error"""
        self.status_var.set("Headline generation failed")
        messagebox.showerror("Error", f"Headline generation failed: {error_msg}")

def main():
    root = tk.Tk()
    app = StockAnalyzerGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()