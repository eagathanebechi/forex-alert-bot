"""
MODULE 5: Trend Snapshot Dashboard
Summary table for trend direction, strength, and capital flow
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

class TrendDashboard:
    """
    Synthesizes trend, flow, and positioning into a single readable assessment
    """

    def __init__(self, settings: Dict):
        self.settings = settings
        self.dashboard_history = {}

    def calculate_trend_direction(self, series: pd.Series, period: int) -> Tuple[str, float]:
        """
        Calculate trend direction and strength
        Returns: (direction, strength_score)
        """
        if len(series) < period:
            return "Sideways", 0.0

        recent = series.iloc[-period:]

        # Linear regression slope
        x = np.arange(len(recent))
        y = recent.values

        # Calculate slope
        slope = np.polyfit(x, y, 1)[0]

        # Normalize slope
        avg_price = recent.mean()
        normalized_slope = slope / avg_price if avg_price != 0 else 0

        # Strength based on R-squared and consistency
        predictions = np.polyval(np.polyfit(x, y, 1), x)
        ss_res = np.sum((y - predictions) ** 2)
        ss_tot = np.sum((y - np.mean(y)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0

        strength = abs(normalized_slope) * r_squared

        # Direction
        if normalized_slope > 0.001:
            direction = "Uptrend 📈"
        elif normalized_slope < -0.001:
            direction = "Downtrend 📉"
        else:
            direction = "Sideways ➡️"

        return direction, strength

    def classify_strength(self, strength: float) -> str:
        """Classify trend strength"""
        thresholds = self.settings['strength_thresholds']

        if strength >= thresholds['strong']:
            return "Strong 💪"
        elif strength >= thresholds['moderate']:
            return "Moderate ⚖️"
        elif strength >= thresholds['weak']:
            return "Weak 😴"
        else:
            return "Noisy 🌊"

    def evaluate_price_trend(self, df: pd.DataFrame, period: int) -> Dict:
        """Evaluate price trend over anchor period"""
        direction, strength = self.calculate_trend_direction(df['close'], period)
        strength_label = self.classify_strength(strength)

        return {
            'direction': direction,
            'strength': strength_label,
            'strength_score': strength,
            'period': period
        }

    def evaluate_cvd_trend(self, df: pd.DataFrame, period: int) -> Dict:
        """Evaluate CVD trend"""
        if 'cvd' not in df.columns:
            return {'direction': "Unknown", 'strength': "N/A", 'strength_score': 0}

        direction, strength = self.calculate_trend_direction(df['cvd'], period)
        strength_label = self.classify_strength(strength)

        return {
            'direction': direction,
            'strength': strength_label,
            'strength_score': strength,
            'period': period
        }

    def evaluate_oi_trend(self, df: pd.DataFrame, period: int) -> Dict:
        """Evaluate Open Interest trend"""
        if 'oi_smooth' not in df.columns:
            return {'direction': "Unknown", 'strength': "N/A", 'strength_score': 0}

        direction, strength = self.calculate_trend_direction(df['oi_smooth'], period)
        strength_label = self.classify_strength(strength)

        return {
            'direction': direction,
            'strength': strength_label,
            'strength_score': strength,
            'period': period
        }

    def synthesize_interpretation(self, price_trend: Dict, cvd_trend: Dict, 
                                  oi_trend: Dict, volume_data: Dict) -> str:
        """
        Synthesize all trends into a single market assessment
        """
        p_dir = price_trend['direction']
        c_dir = cvd_trend['direction']
        o_dir = oi_trend['direction']

        # Check for divergences
        price_up = 'Uptrend' in p_dir
        price_down = 'Downtrend' in p_dir
        cvd_up = 'Uptrend' in c_dir
        cvd_down = 'Downtrend' in c_dir
        oi_up = 'Uptrend' in o_dir

        # Combined interpretation
        if price_up and cvd_up and oi_up:
            return "Strong Longs 🟢: Price, CVD, OI all aligned bullish"
        elif price_up and cvd_down:
            return "Bullish Divergence ⚠️: Price rising but CVD falling - weakening"
        elif price_up and not oi_up:
            return "Fragile Rally 🟡: Price up but no new positions opening"
        elif price_down and cvd_down and oi_up:
            return "Bearish Reversal 🔴: Price falling with new shorts opening"
        elif price_down and cvd_up:
            return "Bearish Divergence ⚠️: Price falling but CVD rising - potential reversal"
        elif price_down and not oi_up:
            return "Short Squeeze Potential 🟠: Price down but positions closing"
        elif 'Sideways' in p_dir:
            return "Consolidation ⚪: Market indecision, wait for breakout"
        else:
            return "Mixed Signals 🌊: Conflicting signals, exercise caution"

    def analyze_flow_section(self, df: pd.DataFrame) -> Dict:
        """
        Analyze real-time flow for current bar
        Volume, Volume Delta, OI Delta
        """
        if len(df) < 2:
            return {}

        results = {}

        # Volume flow
        if 'volume' in df.columns:
            current_vol = df['volume'].iloc[-1]
            vol_sma = df['volume'].rolling(window=20).mean().iloc[-1]
            vol_ratio = current_vol / vol_sma if vol_sma > 0 else 1

            if vol_ratio >= 3:
                vol_flow = "Spike 🔥"
            elif vol_ratio >= 2:
                vol_flow = "Very High 📈"
            elif vol_ratio >= 1.5:
                vol_flow = "High 📊"
            elif vol_ratio >= 1:
                vol_flow = "Moderate 📉"
            else:
                vol_flow = "Low 😴"

            results['volume'] = {'value': current_vol, 'flow': vol_flow, 'ratio': vol_ratio}

        # Volume Delta flow
        if 'volume_delta' in df.columns:
            current_vdelta = df['volume_delta'].iloc[-1]
            vdelta_sma = df['volume_delta'].rolling(window=20).mean().iloc[-1]

            if abs(current_vdelta) > abs(vdelta_sma) * 2:
                vdelta_flow = "Spike 🔥"
            elif abs(current_vdelta) > abs(vdelta_sma) * 1.5:
                vdelta_flow = "High 📊"
            else:
                vdelta_flow = "Moderate 📉"

            results['volume_delta'] = {'value': current_vdelta, 'flow': vdelta_flow}

            # Divergence label
            price_direction = 1 if df['close'].iloc[-1] > df['open'].iloc[-1] else -1
            delta_direction = 1 if current_vdelta > 0 else -1

            if price_direction > 0 and delta_direction > 0:
                results['delta_divergence'] = "▲▲ Strong Buy Pressure"
            elif price_direction < 0 and delta_direction < 0:
                results['delta_divergence'] = "▼▼ Strong Sell Pressure"
            elif price_direction < 0 and delta_direction > 0:
                results['delta_divergence'] = "▲ Buyers absorbing selling"
            elif price_direction > 0 and delta_direction < 0:
                results['delta_divergence'] = "▼ Sellers absorbing buying"
            else:
                results['delta_divergence'] = "• Market Indecision"

        # OI flow
        if 'oi_smooth' in df.columns:
            current_oi = df['oi_smooth'].iloc[-1]
            oi_change = current_oi - df['oi_smooth'].iloc[-2]

            if abs(oi_change) > abs(df['oi_smooth'].std()) * 2:
                oi_flow = "Spike 🔥"
            elif abs(oi_change) > abs(df['oi_smooth'].std()):
                oi_flow = "High 📊"
            else:
                oi_flow = "Moderate 📉"

            results['oi'] = {'value': current_oi, 'flow': oi_flow, 'change': oi_change}

        return results

    def calculate_premium_index(self, df: pd.DataFrame) -> str:
        """
        For forex, we simulate premium index using price momentum
        In crypto, this would compare perpetual vs spot
        """
        if len(df) < 20:
            return "Balanced ⚪"

        momentum = (df['close'].iloc[-1] - df['close'].iloc[-20]) / df['close'].iloc[-20]

        if momentum > 0.02:
            return "Long Bias 🟢"
        elif momentum < -0.02:
            return "Short Bias 🔴"
        else:
            return "Balanced ⚪"

    def generate_dashboard(self, df: pd.DataFrame, symbol: str, 
                          volume_data: Dict) -> Dict:
        """Generate complete dashboard for a symbol"""
        # Use minor period as default anchor
        anchor_period = self.settings['evaluation_periods']['minor']

        # Evaluate trends
        price_trend = self.evaluate_price_trend(df, anchor_period)
        cvd_trend = self.evaluate_cvd_trend(df, anchor_period)
        oi_trend = self.evaluate_oi_trend(df, anchor_period)

        # Synthesize interpretation
        interpretation = self.synthesize_interpretation(price_trend, cvd_trend, oi_trend, volume_data)

        # Flow section
        flow = self.analyze_flow_section(df)

        # Premium index
        premium = self.calculate_premium_index(df)

        dashboard = {
            'symbol': symbol,
            'timestamp': pd.Timestamp.now(),
            'trend_section': {
                'price': price_trend,
                'cvd': cvd_trend,
                'oi': oi_trend
            },
            'combined_interpretation': interpretation,
            'flow_section': flow,
            'premium_index': premium
        }

        self.dashboard_history[symbol] = dashboard
        return dashboard

    def format_dashboard_message(self, dashboard: Dict) -> str:
        """Format dashboard for Telegram message"""
        d = dashboard

        msg = f"""
📊 *TREND SNAPSHOT: {d['symbol']}*
⏰ {d['timestamp'].strftime('%H:%M:%S')}

*📈 TREND SECTION*
`Price:   `{d['trend_section']['price']['direction']} | {d['trend_section']['price']['strength']}
`CVD:     `{d['trend_section']['cvd']['direction']} | {d['trend_section']['cvd']['strength']}
`OI:      `{d['trend_section']['oi']['direction']} | {d['trend_section']['oi']['strength']}

*🎯 COMBINED READ*
{d['combined_interpretation']}

*💨 FLOW SECTION*
"""

        if d['flow_section']:
            if 'volume' in d['flow_section']:
                msg += f"`Volume:  `{d['flow_section']['volume']['flow']}\n"
            if 'volume_delta' in d['flow_section']:
                msg += f"`Vol Δ:   `{d['flow_section']['volume_delta']['flow']}\n"
            if 'delta_divergence' in d['flow_section']:
                msg += f"`Diverg:  `{d['flow_section']['delta_divergence']}\n"
            if 'oi' in d['flow_section']:
                msg += f"`OI:      `{d['flow_section']['oi']['flow']}\n"

        msg += f"
`Premium: `{d['premium_index']}"

        return msg
