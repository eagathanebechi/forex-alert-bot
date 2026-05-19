"""
MODULE 4: Volume & Capital Flow
Volume Activity Meter, CVD, and Open Interest analysis
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

class VolumeFlow:
    """
    Three complementary tools:
    - Volume Activity Meter
    - Cumulative Volume Delta (CVD)
    - Open Interest proxy (using volume patterns)
    """

    def __init__(self, settings: Dict):
        self.settings = settings
        self.volume_history = {}  # symbol -> volume data
        self.cvd_history = {}     # symbol -> CVD series

    def calculate_volume_baseline(self, df: pd.DataFrame, period: int = 20) -> pd.Series:
        """Calculate volume baseline (SMA)"""
        if 'volume' not in df.columns:
            return pd.Series([0] * len(df))
        return df['volume'].rolling(window=period).mean()

    def classify_volume_activity(self, df: pd.DataFrame) -> Tuple[str, float]:
        """
        Classify current bar volume activity
        Returns: (classification, ratio)
        """
        if 'volume' not in df.columns or len(df) < 20:
            return "Unknown", 0.0

        current_volume = df['volume'].iloc[-1]
        baseline = self.calculate_volume_baseline(df).iloc[-1]

        if baseline == 0 or np.isnan(baseline):
            return "Unknown", 0.0

        ratio = current_volume / baseline

        if ratio >= self.settings['extreme_volume_multiplier']:
            return "Extreme 🔥", ratio
        elif ratio >= 2.0:
            return "Very High 📈", ratio
        elif ratio >= 1.5:
            return "High 📊", ratio
        elif ratio >= 1.0:
            return "Moderate 📉", ratio
        else:
            return "Low 😴", ratio

    def calculate_cvd(self, df: pd.DataFrame, visible_length: int = 50) -> pd.DataFrame:
        """
        Calculate Cumulative Volume Delta
        Estimates buying vs selling pressure from price action
        """
        df = df.copy()

        if 'volume' not in df.columns:
            df['volume_delta'] = 0
            df['cvd'] = 0
            return df

        # Estimate volume delta from price action
        # Bullish candle = more buying volume
        # Bearish candle = more selling volume
        close = df['close']
        open_p = df['open']
        high = df['high']
        low = df['low']
        volume = df['volume']

        # Volume delta estimation
        range_size = high - low
        range_size = range_size.replace(0, 0.0001)  # Avoid division by zero

        # Buy volume estimate: close position within range
        buy_ratio = (close - low) / range_size
        buy_ratio = buy_ratio.clip(0, 1)

        sell_ratio = (high - close) / range_size
        sell_ratio = sell_ratio.clip(0, 1)

        df['buy_volume'] = volume * buy_ratio
        df['sell_volume'] = volume * sell_ratio
        df['volume_delta'] = df['buy_volume'] - df['sell_volume']

        # Cumulative Volume Delta
        df['cvd'] = df['volume_delta'].cumsum()

        # Visible length CVD (recent only)
        if len(df) > visible_length:
            df['cvd_visible'] = df['cvd'] - df['cvd'].iloc[-visible_length]
        else:
            df['cvd_visible'] = df['cvd']

        return df

    def analyze_cvd_divergence(self, df: pd.DataFrame) -> Optional[str]:
        """
        Detect CVD divergence with price
        Returns divergence signal if detected
        """
        if len(df) < 10 or 'cvd' not in df.columns:
            return None

        # Calculate slopes
        price_change = df['close'].iloc[-1] - df['close'].iloc[-10]
        cvd_change = df['cvd'].iloc[-1] - df['cvd'].iloc[-10]

        if price_change > 0 and cvd_change < 0:
            return "Bearish Divergence ⚠️: Price rising, CVD falling"
        elif price_change < 0 and cvd_change > 0:
            return "Bullish Divergence 🟢: Price falling, CVD rising"
        elif price_change > 0 and cvd_change > 0:
            return "Bullish Confirmation ✅"
        elif price_change < 0 and cvd_change < 0:
            return "Bearish Confirmation 🔴"

        return None

    def estimate_open_interest(self, df: pd.DataFrame, period: int = 50) -> pd.DataFrame:
        """
        Estimate Open Interest proxy from volume patterns
        Rising OI = new positions opening
        Falling OI = positions closing
        """
        df = df.copy()

        if 'volume' not in df.columns:
            df['oi_proxy'] = 0
            return df

        # OI proxy: cumulative volume with decay
        volume = df['volume']

        # Simple OI estimation: rising volume with trend = new positions
        price_direction = np.where(df['close'] > df['open'], 1, -1)

        # OI proxy calculation
        df['oi_proxy'] = volume * price_direction
        df['oi_cumulative'] = df['oi_proxy'].cumsum()

        # Smooth OI
        df['oi_smooth'] = df['oi_cumulative'].rolling(window=period).mean()

        return df

    def analyze_oi_context(self, df: pd.DataFrame) -> str:
        """Analyze Open Interest context"""
        if 'oi_smooth' not in df.columns or len(df) < 20:
            return "Unknown"

        current_oi = df['oi_smooth'].iloc[-1]
        prev_oi = df['oi_smooth'].iloc[-20]

        price_change = df['close'].iloc[-1] - df['close'].iloc[-20]

        if current_oi > prev_oi and price_change > 0:
            return "New Longs Opening 🟢"
        elif current_oi > prev_oi and price_change < 0:
            return "New Shorts Opening 🔴"
        elif current_oi < prev_oi:
            return "Positions Closing ⚪"
        else:
            return "OI Stable ⚪"

    def analyze_all(self, df: pd.DataFrame, symbol: str) -> Dict:
        """Run all volume analyses"""
        # Volume Activity
        vol_class, vol_ratio = self.classify_volume_activity(df)

        # CVD Analysis
        df = self.calculate_cvd(df)
        cvd_divergence = self.analyze_cvd_divergence(df)

        # OI Analysis
        df = self.estimate_open_interest(df)
        oi_context = self.analyze_oi_context(df)

        # Store history
        self.volume_history[symbol] = {
            'volume_class': vol_class,
            'volume_ratio': vol_ratio,
            'cvd_divergence': cvd_divergence,
            'oi_context': oi_context,
            'current_cvd': df['cvd'].iloc[-1] if 'cvd' in df.columns else 0,
            'current_oi': df['oi_smooth'].iloc[-1] if 'oi_smooth' in df.columns else 0
        }

        return self.volume_history[symbol]

    def check_extreme_volume_alert(self, df: pd.DataFrame, symbol: str) -> Optional[Dict]:
        """Check for extreme volume activity alert"""
        vol_class, vol_ratio = self.classify_volume_activity(df)

        if "Extreme" in vol_class or "Very High" in vol_class:
            return {
                'type': 'extreme_volume',
                'symbol': symbol,
                'volume_class': vol_class,
                'volume_ratio': vol_ratio,
                'price': df['close'].iloc[-1],
                'message': f"🔥 EXTREME VOLUME on {symbol}: {vol_class} ({vol_ratio:.2f}x baseline)"
            }

        return None
