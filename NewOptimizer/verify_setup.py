
import sys
import os

try:
    import pandas as pd
    import numpy as np
    import scipy
    import yfinance as yf
    import matplotlib
    import seaborn
    import requests
    print("All libraries imported successfully.")
except ImportError as e:
    print(f"Missing library: {e}")
    sys.exit(1)

try:
    from new_optimizer import config
    from new_optimizer.data import DataManager
    from new_optimizer.optimization import EfficientFrontier
    from new_optimizer.mesh import MeshOptimizer
    from new_optimizer.signals import SignalGenerator
    print("NewOptimizer package imported successfully.")
except ImportError as e:
    print(f"Error importing NewOptimizer: {e}")
    sys.exit(1)

print("Verification Passed.")
