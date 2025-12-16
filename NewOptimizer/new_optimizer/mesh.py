
import pandas as pd
import numpy as np

class MeshOptimizer:
    def __init__(self, asset_map):
        """
        :param asset_map: Dict mapping tickers to types ('RV_USD', 'RV_MXN', 'RF_MXN', 'RF_USD', 'OTHER')
        """
        self.asset_map = asset_map
        
    def classify_asset(self, ticker):
        return self.asset_map.get(ticker, 'OTHER')

    def discretize_weights(self, weights_df, rounding=0.01, tolerance=0.01, constraints=None):
        """
        Implement the mesh logic to round weights and satisfy constraints.
        
        :param weights_df: DataFrame with 'Ticker' and 'Weight' columns.
        :param constraints: Dict with min/max for each asset type.
        """
        if constraints is None:
            constraints = {
                'RV_USD': {'min': 0, 'max': 1.0},
                'RV_MXN': {'min': 0, 'max': 1.0},
                'RF_MXN': {'min': 0, 'max': 1.0},
                'RF_USD': {'min': 0, 'max': 1.0}
            }
            
        # 1. Sort by weight descending
        df = weights_df.sort_values('Weight', ascending=False).copy()
        df['Type'] = df['Ticker'].apply(self.classify_asset)
        
        # 2. Round Target
        df['TargetWeight'] = (df['Weight'] / rounding).round() * rounding
        
        # 3. Allocation Loop
        final_weights = {} # Ticker -> Weight
        current_sums = {k: 0.0 for k in constraints.keys()} # Type -> Sum
        total_sum = 0.0
        
        # Initialize
        df['FinalWeight'] = 0.0
        
        # First Pass: Try to give TargetWeight if it fits
        for _, row in df.iterrows():
            ticker = row['Ticker']
            atype = row['Type']
            prop_weight = row['TargetWeight']
            
            if prop_weight <= 0:
                continue
            
            # Check constraints
            if atype in constraints:
                c_min = constraints[atype].get('min', 0)
                c_max = constraints[atype].get('max', 1)
                
                # Available space in type
                available_type = c_max - current_sums[atype]
                # Available space total
                available_total = 1.0 + tolerance - total_sum
                
                # Actual alloc
                alloc = min(prop_weight, available_type, available_total)
                
                # Must be multiple of rounding?
                # Usually yes.
                
                if alloc > 0:
                    final_weights[ticker] = alloc
                    current_sums[atype] += alloc
                    total_sum += alloc
        
        # Second Pass: Fill remaining space to reach 100% or Min constraints
        # ... logic similar to R script 'ajustar_minimos' ...
        # Simplified for now: Normalize if needed or fill gap.
        
        # R logic fills gaps distributively.
        # Let's verify min constraints
        for atype, limits in constraints.items():
            c_min = limits.get('min', 0)
            current = current_sums[atype]
            
            if current < c_min - tolerance:
                # Need to add weight
                shortfall = c_min - current
                # Add to existing assets of this type
                assets_of_type = [t for t, w in final_weights.items() if self.classify_asset(t) == atype]
                
                if not assets_of_type:
                    # Find candidates from original list
                    candidates = df[df['Type'] == atype]['Ticker'].tolist()
                    if candidates:
                        assets_of_type = [candidates[0]] # Take best
                        final_weights[candidates[0]] = 0.0

                if assets_of_type:
                    # Distribute shortfall
                    for t in assets_of_type:
                        add = shortfall / len(assets_of_type)
                        add = np.ceil(add / rounding) * rounding # Round up
                        final_weights[t] += add
                        current_sums[atype] += add
                        total_sum += add

        # Normalize total sum to 1.0 if exceeded (or close enough)
        # R script does simplified normalization.
        
        # Format output
        result = []
        for t, w in final_weights.items():
            if w > 0:
                result.append({'Ticker': t, 'Weight': w, 'Type': self.classify_asset(t)})
                
        return pd.DataFrame(result)
