
import pandas as pd
import numpy as np
from datetime import timedelta
from .data import DataManager
from .estimates import RobustEstimator
from .optimization import EfficientFrontier
from .mesh import MeshOptimizer
from .signals import SignalGenerator
from . import config

class BacktestRunner:
    def __init__(self, start_date='2010-01-01', backtest_start='2020-01-01', asset_map=None, constraints=None):
        self.start_date = start_date
        self.backtest_start = backtest_start
        # hard coded base_fondos
        self.asset_map = asset_map or {
            'SPY': 'RV_USD', 'QQQ': 'RV_USD', 'VGK': 'RV_USD', 
            'ROBO': 'RV_USD', 'XLV': 'RV_USD', 'ACWI': 'RV_USD',
            'SHV': 'RF_USD', 'SHY': 'RF_USD', 'ISTB': 'RF_USD',
            'IPC': 'RV_MXN'
        }
        self.constraints = constraints or {
            'RV_USD': {'min': 0.05, 'max': 0.95},
            'RV_MXN': {'min': 0.0, 'max': 0.60},
            'RF_MXN': {'min': 0.0, 'max': 0.80},
            'RF_USD': {'min': 0.0, 'max': 0.50}
        }
        
        self.dm = DataManager()
        self.mesh_opt = MeshOptimizer(self.asset_map)
        self.sig_gen = SignalGenerator(self.asset_map)
        self.df = None
        self.robust_est = None

    def load_data(self):
        print("Loading Data...")
        self.df = self.dm.get_merged_data(start_date=self.start_date)
        if self.df.empty:
            raise ValueError("Data Manager returned empty dataframe!")
        
        # Ensure datetime
        if not np.issubdtype(self.df['Date'].dtype, np.datetime64):
            self.df['Date'] = pd.to_datetime(self.df['Date'])
            
        print("Initializing Robust Estimator...")
        self.robust_est = RobustEstimator(self.df)
        
    def run(self):
        if self.df is None:
            self.load_data()
            
        print(f"Starting Backtest from {self.backtest_start}...")
        
        # Get monthly rebalance dates
        # Use resample MS (Month Start)
        temp_idx = self.df.set_index('Date')
        monthly_dates = temp_idx.resample('MS').first().index
        monthly_dates = monthly_dates[monthly_dates >= self.backtest_start]
        
        history = []
        
        for rebal_date in monthly_dates:
            # print(f"Processing {rebal_date.date()}...", end=" ")
            
            # 1. Estimates
            try:
                mu, sigma = self.robust_est.get_robust_estimates(rebal_date)
            except Exception as e:
                print(f"[{rebal_date.date()}] Estimate Error: {e}")
                continue
                
            # 2. Filter Assets
            # Drop NaNs
            valid_assets = mu.dropna().index
            
            # Enforce Asset Map Universe (if restricted)
            # If asset_map is provided, we only want to optimize over those assets.
            allowed_assets = list(self.asset_map.keys())
            # Intersect
            valid_assets = [a for a in valid_assets if a in allowed_assets]

            # Further filtering: Do we have enough constraints met?
            # Example: If all RV_USD are NaN, can we satisfy min 5%?
            # The optimization will fail if boundaries are violated.
            # We assume EfficientFrontier handles this or fails gracefully.
            
            if len(valid_assets) < 2:
                print(f"[{rebal_date.date()}] Not enough valid assets ({len(valid_assets)}). Skipping.")
                continue
                
            mu = mu[valid_assets]
            sigma = sigma.loc[valid_assets, valid_assets]
            
            # 3. Optimization
            ef = EfficientFrontier(mu, sigma)
            
            # Check for minimal feasibility?
            # Just run it.
            frontier = ef.compute_frontier(n_points=20, silent=True)
            
            if frontier.empty:
                print(f"[{rebal_date.date()}] Optimization Failed (Empty Frontier).")
                continue
            
             # Pick Best Sharpe
            # Handle case where all sharpes are NaN or negative?
            if frontier['sharpe'].isnull().all():
                 # Fallback to Min Vol
                 optimal = frontier.iloc[0] # Lowest vol usually first
            else:
                 optimal = frontier.loc[frontier['sharpe'].idxmax()]
                 
            raw_weights = dict(zip(mu.index, optimal['weights']))
            print(f"DEBUG: Raw Weights: {raw_weights}") 

            # 4. Mesh
            w_df = pd.DataFrame([{'Ticker': k, 'Weight': v} for k,v in raw_weights.items()])
            
            # Mesh Discretization
            try:
                mesh_weights_df = self.mesh_opt.discretize_weights(w_df, constraints=self.constraints)
                if mesh_weights_df.empty:
                    print(f"[{rebal_date.date()}] Mesh returned empty DF!")
                    continue
                
                mesh_weights = dict(zip(mesh_weights_df['Ticker'], mesh_weights_df['Weight']))
                print(f"DEBUG: Mesh Weights: {mesh_weights}") 
            except Exception as e:
                print(f"[{rebal_date.date()}] Mesh Error: {e}")
                continue

            # 5. Signals
            # Ensure mesh_weights is not empty
            if not mesh_weights:
                print(f"[{rebal_date.date()}] Mesh Weights Empty post-processing.")
                continue

            # DEBUG: Print mesh weights summary
            # print(f"DEBUG Mesh: {len(mesh_weights)} items. Top: {list(mesh_weights.items())[:3]}")

            final_portfolio, trades = self.sig_gen.update_signals(mesh_weights)
            
            if not final_portfolio:
                 print(f"[{rebal_date.date()}] SignalGenerator returned empty portfolio.")
                 # Print state logic
                 # print(f"DEBUG Signals: Current Port: {self.sig_gen.current_portfolio}")
            
            # Store
            snapshot = final_portfolio.copy()
            snapshot['Date'] = rebal_date
            history.append(snapshot)
            print(f"[{rebal_date.date()}] Success. {len(final_portfolio)} assets.")
            
        history_df = pd.DataFrame(history)
        if not history_df.empty:
            history_df = history_df.set_index('Date').fillna(0.0)
            
        return history_df

if __name__ == "__main__":
    runner = BacktestRunner(backtest_start='2023-01-01') # Short test
    res = runner.run()
    print("Result Head:")
    print(res.head())
