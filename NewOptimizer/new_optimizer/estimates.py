
import numpy as np
import pandas as pd

class RobustEstimator:
    def __init__(self, data_df):
        """
        :param data_df: DataFrame with Date column and Asset columns.
        """
        # Ensure Datetime Index and sorted
        self.data_df = data_df.copy()
        if 'Date' in self.data_df.columns:
            self.data_df['Date'] = pd.to_datetime(self.data_df['Date'])
            self.data_df = self.data_df.set_index('Date').sort_index()
            
        # Pre-compute metrics to ensure speed
        self._precompute_metrics()
        
    def _precompute_metrics(self):
        """
        Pre-calculate Rolling and Expanding metrics using Vectorized operations.
        This replaces the slow iterative R-logic loop.
        """
        # Constants
        TRADING_DAYS_YEAR = 252
        LONG_TERM_YEARS = 7
        SHORT_TERM_YEARS = 1
        
        # Windows
        w_long = int(LONG_TERM_YEARS * TRADING_DAYS_YEAR)
        w_short = int(SHORT_TERM_YEARS * TRADING_DAYS_YEAR)
        
        # Daily Returns
        daily_rets = self.data_df.pct_change()
        
        # 1. Long Term Metrics (7-Year Windows)
        # CAGR of 7-year window: (Price_t / Price_{t-7y})^(1/7) - 1
        # rolling() allows us to efficienty calculate this.
        # Shift is faster for simple Price lag.
        
        # Lagged Prices for 7 years
        # el precio de hace exactamente7 años
        price_lag_long = self.data_df.shift(w_long)
        
        # Rolling 7y CAGR (Series)
        # Handle division by zero or negative if relevant (unlikely for prices)
        rw_7y_cagr = (self.data_df / price_lag_long).pow(1/LONG_TERM_YEARS) - 1
        
        # Rolling 7y Volatility (Annualized)
        # cada dia el calculo de la volatilidad se realiza sobre los ultimos 7 años de Rendimientos Diarios
        # da una medida de riesgo que es sensible a los cambios recientes pero que aun conserva la perspectiva
        # de largo plazo de 7 años
        rw_7y_vol = daily_rets.rolling(w_long).std() * np.sqrt(TRADING_DAYS_YEAR)
        
        # "Robust" Long Term = Average of all available 7-year windows up to time t.
        # This is the Expanding Mean of the Rolling Series.
        # We need min_periods=1 to start collecting as soon as we have one 7y window.
        # expanding crece con cada nuevo dia
        # es la media de todos los CAGR_7y calculados desde que tienes 7 años de datos hasta history
        # implementa el rendi_rob del script de R
        self.long_term_ret_avg = rw_7y_cagr.expanding(min_periods=1).mean()
        self.long_term_vol_avg = rw_7y_vol.expanding(min_periods=1).mean()
        
        # 2. Short Term Metrics (1-Year Window)
        # Simple Return for last 1 year: Price_t / Price_{t-1y} - 1 (Not CAGR)
        price_lag_short = self.data_df.shift(w_short)
        self.short_term_ret = (self.data_df / price_lag_short) - 1
        
        # Short Term Volatility (Annualized)
        self.short_term_vol = daily_rets.rolling(w_short).std() * np.sqrt(TRADING_DAYS_YEAR)
        
        # 3. Short Term Correlation (Rolling 1 Year)
        # We can't easily pre-compute full covariance matrices for every day in vector way 
        # without huge memory (N x N x T). 
        # We will compute Correlation on demand (O(N^2 * 252) is fast enough for one date).
        # OR we can cache daily returns for quick access.
        self.daily_rets = daily_rets
        self.w_short = w_short

    def get_robust_estimates(self, anchor_date):
        """
        Get the blended metrics for a specific date.
        O(1) lookup for means/vols.
        """
        if anchor_date not in self.long_term_ret_avg.index:
            # Try finding nearest previous date (asof)
            idx = self.long_term_ret_avg.index.get_indexer([anchor_date], method='pad')
            if idx[0] == -1:
                 raise ValueError(f"Date {anchor_date} is before start of data.")
            anchor_date = self.long_term_ret_avg.index[idx[0]]
            
        # Lookup Metrics
        avg_lt_ret = self.long_term_ret_avg.loc[anchor_date]
        avg_lt_vol = self.long_term_vol_avg.loc[anchor_date]
        
        st_ret = self.short_term_ret.loc[anchor_date]
        st_vol = self.short_term_vol.loc[anchor_date]
        
        # Blending Logic
        # Return: (LT * 6/9) + (ST * -1 * 3/9)
        # checar para definir bien despues
        final_exp_ret = (avg_lt_ret * (6/9)) + (st_ret * -1 * (3/9))
        
        # Vol: (ST * 1/3) + (LT * 2/3)
        # tambien checar aqui
        final_vol = (st_vol * (1/3)) + (avg_lt_vol * (2/3))
        
        # Covariance Matrix
        # Need Short Term Correlation Matrix (Last 1 year)
        # Slice daily returns
        # End = anchor_date. Start = anchor_date - 1 year (approx 252 rows)
        
        # Use integer slicing for speed if possible, or date slicing
        # Date slicing:
        window_end_dt = anchor_date
        # We can use the pre-calculated window size logic or just use date delta
        # Using index slicing is safest to match the pre-calc windows exactly
        # But for 'corr', simple 1 year history is fine.
        
        # Let's use iloc to get exact window size used for 'st_vol'
        loc_idx = self.data_df.index.get_loc(anchor_date)
        start_idx = max(0, loc_idx - self.w_short + 1)
        
        subset_rets = self.daily_rets.iloc[start_idx : loc_idx+1]
        # calcula la matriz de corr usando los rendimientos diarios del ultimo año (w_short)
        st_corr = subset_rets.corr()
        
        # Reconstruct Sigma
        # Sigma = diag(vol) * Corr * diag(vol)
        # final vol (volatilidad final pronosticada) para construir la matriz diagonal de volatilidades (D)
        # el solver ahora minimiza el riesgo usando la matriz de covarianza que incorpora nuestro
        # pronostico de riesgo individual (la volatilidad final) 
        vol_vec = final_vol.reindex(st_corr.index).fillna(0).values
        D = np.diag(vol_vec)
        
        sigma_values = D @ st_corr.values @ D
        sigma = pd.DataFrame(sigma_values, index=st_corr.index, columns=st_corr.columns)
        
        # Clean NaNs
        final_exp_ret = final_exp_ret.dropna()
        valid_assets = final_exp_ret.index.intersection(sigma.index)
        # vector de rendimientos esperados y la matriz de covarianza ajustada
        # esto para utilizar en el motor de optimizacion para calcular los pesos
        # optimos del portafolio en la fecha anchor_date
        return final_exp_ret[valid_assets], sigma.loc[valid_assets, valid_assets]
