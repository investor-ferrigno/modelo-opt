
import os
from datetime import datetime

# Banxico Token (from R script)
BANXICO_TOKEN = "5b66ddb42fd993ee13793b77097cb49f92a9d2c24c8d25271130e6f5e7e8a482"

# Banxico Series Mapping
# SF63528 = FIX
# SF43936 = TIIE 28 Days (often used as proxy, checking R script usage: 'SF43936' might be CETES or similar)
# Note: R script mentions SF43936 and SF343410. 
# Looking at R script line 92-96:
# fix_data <- banxico.series[[1]] -> SF63528
# cierre_data <- banxico.series[[3]] -> SF343410 (TP_CJ?)
# The R script has: banxico.tickers <- c('SF63528','SF43936','SF343410')
# We will use these.
BANXICO_SERIES = {
    'FIX': 'SF63528',
    'CETES28': 'SF43936', # Often verified as CETES 28 days
    'USDMXN_CLOSE': 'SF343410' 
}

# Tickers
# From R script line 32: new <- c("SPY", "QQQ", "VGK", "ROBO", "XLV", "ACWI", "SHV", "SHY", "ISTB")
# And line 115: "^MXX" (IPC)
ETF_TICKERS = ["SPY", "QQQ", "VGK", "ROBO", "XLV", "ACWI", "SHV", "SHY", "ISTB"]
INDEX_TICKERS = ["^MXX"]

# Dates
START_DATE = "1993-01-01" # From R script line 36
TODAY = datetime.today().strftime('%Y-%m-%d')
