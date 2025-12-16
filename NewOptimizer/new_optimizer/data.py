
import requests
import pandas as pd
import yfinance as yf
import numpy as np
from datetime import datetime
from . import config

class BanxicoClient:
    def __init__(self, token):
        self.token = token
        self.base_url = "https://www.banxico.org.mx/SieAPIRest/service/v1/series"

    def get_series(self, series_id, start_date, end_date):
        """
        Fetch data for a specific series from Banxico API.
        """
        url = f"{self.base_url}/{series_id}/datos/{start_date}/{end_date}"
        headers = {"Bmx-Token": self.token}
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            data = response.json()
            
            # Extract data
            if 'bmx' not in data or 'series' not in data['bmx']:
                print(f"Banxico API warning: Unexpected format for {series_id}")
                return pd.DataFrame(columns=['Date', series_id])

            series_data = data['bmx']['series'][0]['datos']
            df = pd.DataFrame(series_data)
            df['fecha'] = pd.to_datetime(df['fecha'], format='%d/%m/%Y')
            df['dato'] = pd.to_numeric(df['dato'], errors='coerce')
            df = df.rename(columns={'fecha': 'Date', 'dato': series_id})
            return df[['Date', series_id]]
        except Exception as e:
            print(f"Error fetching Banxico series {series_id}: {e}")
            return pd.DataFrame(columns=['Date', series_id])

class DataManager:
    def __init__(self):
        self.banxico_client = BanxicoClient(config.BANXICO_TOKEN)

    def fetch_yahoo_data(self, tickers, start_date):
        """
        Fetch adjusted close prices from Yahoo Finance.
        """
        print(f"Fetching Yahoo data for {tickers}...")
        try:
            data = yf.download(tickers, start=start_date, auto_adjust=True)
            if data.empty:
                return pd.DataFrame()
            
            # yfinance return format varies with version. 
            # If multiple tickers, columns are MultiIndex (Price, Ticker).
            # We want 'Close' only.
            
            if isinstance(data.columns, pd.MultiIndex):
                if 'Close' in data.columns.get_level_values(0):
                    data = data['Close']
                # Check if it's still multi-index (Ticker columns)
            elif 'Close' in data.columns:
                 data = data['Close']
                 
            data.index.name = 'Date'
            data.reset_index(inplace=True)
            return data
        except Exception as e:
            print(f"Yahoo Finance Error: {e}")
            return pd.DataFrame()

    def fetch_banxico_data(self):
        """
        Fetch all configured Banxico series.
        """
        start_date = "1900-01-01" 
        end_date = datetime.today().strftime('%Y-%m-%d')
        
        frames = []
        for name, series_id in config.BANXICO_SERIES.items():
            # print(f"Fetching Banxico {name} ({series_id})...")
            df = self.banxico_client.get_series(series_id, start_date, end_date)
            df = df.rename(columns={series_id: name})
            if not df.empty:
                frames.append(df)
        
        # Merge all banxico series
        if not frames:
            return pd.DataFrame()
        
        result = frames[0]
        for df in frames[1:]:
            result = pd.merge(result, df, on='Date', how='outer')
        
        result = result.sort_values('Date')
        return result

    def get_merged_data(self, start_date=config.START_DATE, all_tickers=None):
        """
        Main method to get all data (Yahoo + Banxico) merged and cleaned.
        """
        # 1. Fetch Yahoo Data (ETFs + IPC)
        if all_tickers is None:
            all_tickers = config.ETF_TICKERS + config.INDEX_TICKERS
        yahoo_data = self.fetch_yahoo_data(all_tickers, start_date)
        
        if yahoo_data.empty:
            print("WARNING: Yahoo Data is empty! Check tickers or internet connection.")
            return pd.DataFrame()
        
        # 2. Fetch Banxico Data (USDMXN, etc.)
        banxico_data = self.fetch_banxico_data()
        
        # 3. Merge
        if banxico_data.empty:
            print("WARNING: Banxico Data is empty! Proceeding with only Yahoo Data.")
            merged = yahoo_data
        else:
            merged = pd.merge(yahoo_data, banxico_data, on='Date', how='outer')
            
        merged = merged.sort_values('Date')
        
        # 4. Fill NAs (forward fill)
        merged = merged.ffill() # modern pandas syntax
        
        # 5. Filter for weekends
        if 'Date' in merged.columns:
            merged['weekday'] = merged['Date'].dt.dayofweek
            merged = merged[~merged['weekday'].isin([5, 6])] 
            merged = merged.drop(columns=['weekday'])
        
        # 6. Currency Conversion Logic
        # Ensure we have a USDMXN rate
        if 'USDMXN_CLOSE' in merged.columns and 'FIX' in merged.columns:
            merged['USDMXN'] = merged['USDMXN_CLOSE'].fillna(merged['FIX'])
        elif 'FIX' in merged.columns:
            merged['USDMXN'] = merged['FIX']
        elif 'USDMXN' in merged.columns:
            pass 
        else:
            print("WARNING: No USDMXN data found. Considering 1.0 (No conversion).")
            merged['USDMXN'] = 1.0
            
        merged['USDMXN'] = merged['USDMXN'].fillna(1.0)

        # Convert USD Assets to MXN
        for ticker in config.ETF_TICKERS:
            if ticker in merged.columns:
                merged[ticker] = merged[ticker] * merged['USDMXN']
        
        # Cleanup
        merged = merged.drop(columns=['USDMXN', 'USDMXN_CLOSE', 'FIX', 'CETES28'], errors='ignore')

        # Rename ^MXX to IPC if present
        if '^MXX' in merged.columns:
            merged = merged.rename(columns={'^MXX': 'IPC'})
            
        # Basic validation
        if merged.empty:
            print("ERROR: Final Merged Data is empty.")
        else:
            print(f"Data Loaded Successfully. Shape: {merged.shape}. Cols: {len(merged.columns)}")

        return merged
