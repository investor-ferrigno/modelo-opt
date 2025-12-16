import sys
import os
import pandas as pd
from datetime import timedelta

# Adjust path
sys.path.append(os.getcwd())

from new_optimizer.data import DataManager
from new_optimizer import config

def test_data_fetching():
    print(">>> Testing Data Manager...")
    dm = DataManager()
    
    # 1. Test fetching merged data
    try:
        df = dm.get_merged_data(start_date='2010-01-01')
        print(f"Data Fetched. Shape: {df.shape}")
        if df.empty:
            print("ERROR: Dataframe is empty!")
            return None
            
        print("Columns:", df.columns.tolist())
        print("Date Range:", df['Date'].min(), "to", df['Date'].max())
        
        # Check specific critical columns
        required = ['SPY', 'IPC'] # Minimal set
        missing = [c for c in required if c not in df.columns]
        if missing:
            print(f"WARNING: Missing expected columns: {missing}")
            
        return df
    except Exception as e:
        print(f"ERROR fetching data: {e}")
        return None

if __name__ == "__main__":
    df = test_data_fetching()
