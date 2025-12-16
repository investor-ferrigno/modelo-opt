
import pandas as pd
import numpy as np

class SignalGenerator:
    def __init__(self, asset_map):
        self.asset_map = asset_map
        self.buy_signals = {} # Ticker -> count
        self.sell_signals = {} # Ticker -> count
        self.current_portfolio = {} # Ticker -> Weight
        
    def update_signals(self, optimal_weights, threshold=5):
        """
        Update signal counters based on comparison between current held portfolio and new optimal portfolio.
        
        :param optimal_weights: Dict {Ticker: Weight} from Mesh Optimizer
        :param threshold: Int, months to confirm signal
        """
        # 0. Initial Entry / Rebalancing if empty
        if not self.current_portfolio:
            self.current_portfolio = optimal_weights.copy()
            # Initial trades are just buys
            trades = [{'Sell': None, 'Buy': t, 'Weight': w} for t, w in optimal_weights.items()]
            return self.current_portfolio, trades

        # 1. Compare Current vs Optimal
        all_tickers = set(self.current_portfolio.keys()) | set(optimal_weights.keys())
        
        trades = []
        
        for ticker in all_tickers:
            curr_w = self.current_portfolio.get(ticker, 0.0)
            opt_w = optimal_weights.get(ticker, 0.0)
            
            # Reset signals if direction changes or flat
            # Logic from R:
            # If opt > curr: Buy Signal ++
            # If opt < curr: Sell Signal ++
            
            if opt_w > curr_w:
                self.buy_signals[ticker] = self.buy_signals.get(ticker, 0) + 1
                self.sell_signals[ticker] = 0
            elif opt_w < curr_w:
                self.sell_signals[ticker] = self.sell_signals.get(ticker, 0) + 1
                self.buy_signals[ticker] = 0
            else:
                # Maintain signal? R says: if signal > 0, increment?
                # R script line 1000: "Sin cambio: incrementar la señal que ya estaba activa"
                if self.buy_signals.get(ticker, 0) > 0:
                     self.buy_signals[ticker] += 1
                elif self.sell_signals.get(ticker, 0) > 0:
                     self.sell_signals[ticker] += 1
            
        # 2. Check for Execution
        # Logic: Identify Sells >= Threshold and Buys >= Threshold
        
        sells = [t for t, c in self.sell_signals.items() if c >= threshold and self.current_portfolio.get(t, 0) > 0]
        buys = [t for t, c in self.buy_signals.items() if c >= threshold and self.current_portfolio.get(t, 0) == 0] 
        # R script: Buys usually for new assets (0 weight). R line 1053.
        
        # Sort by signal strength (or magnitude?)
        # R sorts by signal count.
        
        sells.sort(key=lambda t: self.sell_signals[t], reverse=True)
        buys.sort(key=lambda t: self.buy_signals[t], reverse=True)
        
        # Execute Swaps
        # Priority: Swap same asset class
        
        executed_trades = []
        
        new_portfolio = self.current_portfolio.copy()
        
        # Process Sells
        for sell_ticker in sells:
            sell_type = self.asset_map.get(sell_ticker, 'OTHER')
            
            # Find matching Buy
            match_buy = None
            for buy_ticker in buys:
                if buy_ticker in executed_trades: continue # Already processed
                buy_type = self.asset_map.get(buy_ticker, 'OTHER')
                
                # Check Type Match (RF vs RF, RV vs RV)
                # Simplified matching
                is_rf_sell = 'RF' in sell_type
                is_rf_buy = 'RF' in buy_type
                
                if is_rf_sell == is_rf_buy:
                    match_buy = buy_ticker
                    break
            
            if match_buy:
                # Execute Swap
                weight = new_portfolio[sell_ticker]
                del new_portfolio[sell_ticker]
                new_portfolio[match_buy] = weight
                
                executed_trades.append(match_buy)
                trades.append({'Sell': sell_ticker, 'Buy': match_buy, 'Weight': weight})
                
                # Reset signals
                self.sell_signals[sell_ticker] = 0
                self.buy_signals[sell_ticker] = 0
                self.sell_signals[match_buy] = 0
                self.buy_signals[match_buy] = 0
                
        # Update State
        self.current_portfolio = new_portfolio
        
        return new_portfolio, trades

