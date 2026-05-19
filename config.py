"""
Forex Alert Bot - Configuration
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Telegram Configuration
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "YOUR_CHAT_ID_HERE")

# FREE Real-Time API Keys (Get these for better data quality)
# Alpha Vantage: https://www.alphavantage.co/support/#api-key (25 requests/day free)
ALPHA_VANTAGE_KEY = os.getenv("ALPHA_VANTAGE_KEY", None)

# ForexRateAPI: https://forexrateapi.com (free tier, no credit card)
FOREXRATE_API_KEY = os.getenv("FOREXRATE_API_KEY", None)

# Data Quality Setting
# True = Try real-time APIs first (requires keys above)
# False = Use Yahoo Finance only (free but 15-30min delay)
PREFER_REALTIME = os.getenv("PREFER_REALTIME", "false").lower() == "true"

# Forex Pairs to Monitor (Major pairs + your requested ones)
FOREX_PAIRS = [
    "GBPJPY=X", "GBPUSD=X", "USDJPY=X", "EURUSD=X",
    "AUDUSD=X", "USDCAD=X", "EURGBP=X", "NZDUSD=X",
    "USDCHF=X", "EURJPY=X", "GBPAUD=X", "GBPCAD=X",
    "GBPNZD=X", "GBPCHF=X", "EURAUD=X", "EURCAD=X",
    "EURNZD=X", "EURCHF=X", "AUDJPY=X", "CADJPY=X",
    "NZDJPY=X", "CHFJPY=X", "AUDCAD=X", "AUDNZD=X",
    "AUDCHF=X", "CADCHF=X", "NZDCAD=X", "NZDCHF=X"
]

# Priority pairs for real-time data (when using free API keys)
# Alpha Vantage has 25 requests/day limit, so focus on these
PRIORITY_PAIRS = ["GBPJPY=X", "GBPUSD=X", "EURUSD=X"]

# Timeframes for analysis
TIMEFRAMES = {
    "15m": {"interval": "15m", "period": "5d"},
    "1h": {"interval": "1h", "period": "15d"},
    "4h": {"interval": "4h", "period": "1mo"},
    "1d": {"interval": "1d", "period": "3mo"}
}

# Default timeframe for alerts
# RECOMMENDED: "1h" or "4h" for delayed data (Yahoo Finance)
# Can use "15m" if you have real-time API keys
DEFAULT_TIMEFRAME = "1h"

# Scanning interval (minutes)
SCAN_INTERVAL = 15

# Module Settings
SR_SETTINGS = {
    "micro_lookback": 20,
    "minor_lookback": 50,
    "major_lookback": 100,
    "macro_lookback": 200,
    "proximity_multiplier": 0.15,
    "zone_merge_threshold": 0.05
}

TRAILING_STOP_SETTINGS = {
    "length": 14,
    "factor": 3.0,
    "volume_threshold_low": 1.0,
    "volume_threshold_moderate": 1.5,
    "volume_threshold_high": 2.0,
    "volume_threshold_very_high": 3.0,
    "volume_spike_multiplier": 5.0
}

FRACTAL_SETTINGS = {
    "micro_swing_length": 5,
    "minor_swing_length": 10,
    "major_swing_length": 20,
    "macro_swing_length": 40,
    "atr_multiplier_micro": 0.5,
    "atr_multiplier_minor": 1.0,
    "atr_multiplier_major": 1.5,
    "atr_multiplier_macro": 2.0,
    "validate_breaks": True
}

VOLUME_SETTINGS = {
    "baseline_period": 20,
    "extreme_volume_multiplier": 3.0,
    "cvd_length": 50,
    "oi_length": 50
}

DASHBOARD_SETTINGS = {
    "evaluation_periods": {
        "minor": 50,
        "major": 100,
        "macro": 200
    },
    "strength_thresholds": {
        "strong": 0.7,
        "moderate": 0.4,
        "weak": 0.2
    }
}

RISK_SETTINGS = {
    "default_leverage": 30,
    "default_maintenance_margin": 0.5,
    "margin_call_buffer": 0.25
}

ALERT_COOLDOWN = 300  # 5 minutes
LOG_LEVEL = "INFO"
