
from new_optimizer.backtest import BacktestRunner

def main():
    print("Initializing Backtest Runner...")
    runner = BacktestRunner(backtest_start='2020-01-01')
    
    print("Running Backtest...")
    results = runner.run()
    
    if results.empty:
        print("Backtest finished with no results.")
    else:
        print(f"Backtest Complete. Generated {len(results)} periods.")
        print(results.tail())
        results.to_csv("backtest_results.csv")
        print("Results saved to backtest_results.csv")

def run_custom_subset():
    print("\n--- Running Custom Backtest (SPY, QQQ, XLV) ---")
    
    # Define custom map (All RV_USD)
    custom_map = {
        'SPY': 'RV_USD',
        'QQQ': 'RV_USD',
        'XLV': 'RV_USD'
    }
    
    # Initialize Runner
    runner = BacktestRunner(backtest_start='2020-01-01', asset_map=custom_map)
    
    results = runner.run()
    
    if results.empty:
        print("Custom Backtest finished with no results.")
    else:
        print(f"Custom Backtest Complete. Generated {len(results)} periods.")
        print(results.tail())
        results.to_csv("backtest_results_custom.csv")
        print("Saved to backtest_results_custom.csv")

if __name__ == "__main__":
    main() 
    # run_custom_subset()
