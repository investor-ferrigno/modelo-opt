# Optimizer Model (Phase 1)

## Project Flow
The system executes a sequential pipeline to determine the optimal portfolio allocation:

1. Data Fetching: Retrieves financial data from Yahoo Finance (ETFs) and Banxico (Exchange Rates), merging them into a unified, MXN-centric dataset.
2. Robust Estimation: Calculates Expected Returns and Risk using a blended approach of Long-Term (7-year) and Short-Term (1-year) trends.
3. Optimization Engine (Phase 1): Computes the Efficient Frontier using Mean-Variance analysis and selects the "Max Sharpe" portfolio.



## Getting Started
To understand how the model works, start by running the demonstration notebook.

1. Navigate to `NewOptimizer/NbTest/flow_demo.ipynb`
2. Run the code chunks sequentially.
Each section of the notebook corresponds to a step in the logic flow, allowing you to inspect the inputs and outputs of each component (e.g., viewing the Heatmap of the Correlation Matrix before the Optimization step).

## Backtest
To run a historical backtest, run `python NewOptimizer/run_backtest.py`
This will generate backtest_results.csv containing the historical portfolio allocations.

__Note: This model implementation only covers phase 1 (until optimization engine).__
