
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd

def plot_efficient_frontier(frontier_df, current_point=None):
    """
    Plot the Efficient Frontier.
    """
    plt.figure(figsize=(10, 6))
    plt.plot(frontier_df['volatility'], frontier_df['return'], label='Efficient Frontier', color='blue')
    plt.xlabel('Volatility (Annualized %)')
    plt.ylabel('Return (Annualized %)')
    plt.title('Efficient Frontier')
    plt.grid(True, alpha=0.3)
    
    if current_point:
        plt.scatter(current_point['volatility'], current_point['return'], color='red', marker='*', s=200, label='Selected Portfolio')
        
    plt.legend()
    plt.show()

def plot_weights_history(weights_history_df):
    """
    Plot stacked weights over time.
    :param weights_history_df: DataFrame with index 'Date' and columns as Tickers. Values are weights.
    """
    plt.figure(figsize=(12, 8))
    weights_history_df.plot.area(figsize=(12, 8), alpha=0.8, colormap='tab20')
    plt.title('Portfolio Weights Allocation Over Time')
    plt.ylabel('Weight')
    plt.xlabel('Date')
    plt.legend(loc='center left', bbox_to_anchor=(1.0, 0.5))
    plt.tight_layout()
    plt.show()
