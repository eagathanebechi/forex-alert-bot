"""
MODULE 2: Trailing Stop & Range Detector
Multi-layered trailing stop with bias states and volume context
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

class TrailingStopBias:
    """
    Multi-layered trailing stop system with visual bias states
    Bullish, Bearish, Potential Bullish Shift, Potential Bearish Shift
    """

    def __init__(self, settings: Dict):
        self.settings = settings
        self.bias_history = {}  # symbol -> list of bias states

    def calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate Average True Range"""
        high = df['high']
        low = df['low']
        close = df['close']

        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))

        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean()
        return atr

    def calculate_trailing_stop(self, df: pd.DataFrame, length: int, factor: float) -> pd.DataFrame:
        """
        Calculate multi-layered trailing stop
        Uses ATR-based trailing stop with multiple confirmation layers
        """
        df = df.copy()
        atr = self.calculate_atr(df, length)

        # Basic ATR trailing stop
        df['atr'] = atr
        df['upper_band'] = df['high'].rolling(window=length).max() - factor * atr
        df['lower_band'] = df['low'].rolling(window=length).min() + factor * atr

        # Multi-layer confirmation
        df['trend_direction'] = np.where(
            df['close'] > df['upper_band'].shift(1), 1,
            np.where(df['close'] < df['lower_band'].shift(1), -1, 0)
        )

        # Smoothed trend using multiple confirmations
        df['trend_confirm_1'] = df['trend_direction'].rolling(window=3).sum()
        df['trend_confirm_2'] = df['trend_direction'].rolling(window=5).sum()
        df['trend_confirm_3'] = df['trend_direction'].rolling(window=8).sum()

        return df

    def classify_volume(self, df: pd.DataFrame, current_idx: int) -> str:
        """
        Classify volume context at bias change
        Returns: Low, Moderate, High, Very High, Volume Spike
        """
        if 'volume' not in df.columns or current_idx < 20:
            return "Unknown"

        current_volume = df['volume'].iloc[current_idx]
        volume_sma = df['volume'].rolling(window=20).mean().iloc[current_idx]

        if volume_sma == 0 or np.isnan(volume_sma):
            return "Unknown"

        ratio = current_volume / volume_sma

        if ratio >= self.settings['volume_spike_multiplier']:
            return "Volume Spike 🔥"
        elif ratio >= self.settings['volume_threshold_very_high']:
            return "Very High 📈"
        elif ratio >= self.settings['volume_threshold_high']:
            return "High 📊"
        elif ratio >= self.settings['volume_threshold_moderate']:
            return "Moderate 📉"
        else:
            return "Low 😴"

    def determine_bias(self, df: pd.DataFrame) -> Tuple[str, str, Dict]:
        """
        Determine current bias state and volume context

        Returns:
            bias_state: Bullish, Bearish, Potential Bullish Shift, Potential Bearish Shift, Ranging
            volume_context: Volume classification
            details: Additional details dict
        """
        df = self.calculate_trailing_stop(df, self.settings['length'], self.settings['factor'])

        if len(df) < 10:
            return "Unknown", "Unknown", {}

        current_idx = len(df) - 1

        # Get confirmation values
        conf1 = df['trend_confirm_1'].iloc[current_idx]
        conf2 = df['trend_confirm_2'].iloc[current_idx]
        conf3 = df['trend_confirm_3'].iloc[current_idx]

        # Volume context
        volume_context = self.classify_volume(df, current_idx)

        # Determine bias based on multi-layer confirmation
        if conf1 > 0 and conf2 > 0 and conf3 > 0:
            bias = "Bullish Bias 🟢"
        elif conf1 < 0 and conf2 < 0 and conf3 < 0:
            bias = "Bearish Bias 🔴"
        elif conf1 > 0 and conf2 >= 0:
            bias = "Potential Bullish Shift 🟡"
        elif conf1 < 0 and conf2 <= 0:
            bias = "Potential Bearish Shift 🟠"
        else:
            bias = "Ranging ⚪"

        # Calculate stop level
        if 'Bullish' in bias:
            stop_level = df['lower_band'].iloc[current_idx]
        elif 'Bearish' in bias:
            stop_level = df['upper_band'].iloc[current_idx]
        else:
            stop_level = (df['upper_band'].iloc[current_idx] + df['lower_band'].iloc[current_idx]) / 2

        details = {
            'stop_level': stop_level,
            'atr': df['atr'].iloc[current_idx],
            'upper_band': df['upper_band'].iloc[current_idx],
            'lower_band': df['lower_band'].iloc[current_idx],
            'confirmations': {
                'short': conf1,
                'medium': conf2,
                'long': conf3
            }
        }

        return bias, volume_context, details

    def detect_bias_transition(self, df: pd.DataFrame, symbol: str) -> Optional[Dict]:
        """
        Detect if bias has transitioned from previous state
        Returns transition event if detected
        """
        current_bias, volume_context, details = self.determine_bias(df)

        if symbol not in self.bias_history:
            self.bias_history[symbol] = []

        history = self.bias_history[symbol]

        # Check for transition
        if len(history) > 0:
            prev_bias = history[-1]['bias']

            if prev_bias != current_bias and current_bias != "Unknown":
                transition = {
                    'type': 'bias_transition',
                    'symbol': symbol,
                    'from_bias': prev_bias,
                    'to_bias': current_bias,
                    'volume_context': volume_context,
                    'price': df['close'].iloc[-1],
                    'stop_level': details['stop_level'],
                    'message': f"🔄 BIAS TRANSITION: {prev_bias} → {current_bias}\n"
                              f"📊 Volume: {volume_context}\n"
                              f"💰 Price: {df['close'].iloc[-1]:.5f}\n"
                              f"🛑 Stop Level: {details['stop_level']:.5f}"
                }

                history.append({
                    'bias': current_bias,
                    'volume': volume_context,
                    'price': df['close'].iloc[-1],
                    'timestamp': pd.Timestamp.now()
                })

                return transition

        # Update history
        history.append({
            'bias': current_bias,
            'volume': volume_context,
            'price': df['close'].iloc[-1],
            'timestamp': pd.Timestamp.now()
        })

        # Keep only last 50 states
        if len(history) > 50:
            history = history[-50:]
        self.bias_history[symbol] = history

        return None

    def get_current_state(self, df: pd.DataFrame, symbol: str) -> Dict:
        """Get current bias state without triggering transition"""
        bias, volume_context, details = self.determine_bias(df)

        return {
            'bias': bias,
            'volume_context': volume_context,
            'stop_level': details['stop_level'],
            'atr': details['atr'],
            'price': df['close'].iloc[-1]
        }
