"""
Alert Manager
Coordinates all modules and manages alert generation
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional
import logging
from datetime import datetime, timedelta

from modules.sr_zones import SRZones
from modules.trailing_stop import TrailingStopBias
from modules.fractal_structure import FractalStructure
from modules.volume_flow import VolumeFlow
from modules.trend_dashboard import TrendDashboard
from modules.risk_zones import RiskZones
from data_fetcher import ForexDataFetcher
from config import (SR_SETTINGS, TRAILING_STOP_SETTINGS, FRACTAL_SETTINGS,
                    VOLUME_SETTINGS, DASHBOARD_SETTINGS, RISK_SETTINGS,
                    FOREX_PAIRS, PRIORITY_PAIRS, DEFAULT_TIMEFRAME, 
                    TIMEFRAMES, ALERT_COOLDOWN, PREFER_REALTIME,
                    ALPHA_VANTAGE_KEY, FOREXRATE_API_KEY)

logger = logging.getLogger(__name__)

class AlertManager:
    """
    Central manager that coordinates all 6 modules
    Generates comprehensive trading signals
    """

    def __init__(self):
        # Initialize data fetcher with API keys if available
        self.data_fetcher = ForexDataFetcher(
            forexrate_api_key=FOREXRATE_API_KEY,
            alpha_vantage_key=ALPHA_VANTAGE_KEY
        )

        # Initialize all modules
        self.sr_zones = SRZones(SR_SETTINGS)
        self.trailing_stop = TrailingStopBias(TRAILING_STOP_SETTINGS)
        self.fractal = FractalStructure(FRACTAL_SETTINGS)
        self.volume_flow = VolumeFlow(VOLUME_SETTINGS)
        self.dashboard = TrendDashboard(DASHBOARD_SETTINGS)
        self.risk = RiskZones(RISK_SETTINGS)

        # Alert tracking to prevent spam
        self.alert_cooldown = {}

        # Data cache
        self.data_cache = {}
        self.last_scan = None

    def is_cooldown_active(self, alert_key: str) -> bool:
        """Check if alert is in cooldown period"""
        if alert_key not in self.alert_cooldown:
            return False

        last_time = self.alert_cooldown[alert_key]
        if datetime.now() - last_time < timedelta(seconds=ALERT_COOLDOWN):
            return True
        return False

    def set_cooldown(self, alert_key: str):
        """Set cooldown for an alert type"""
        self.alert_cooldown[alert_key] = datetime.now()

    def scan_pair(self, symbol: str, timeframe: str = DEFAULT_TIMEFRAME, 
                  prefer_realtime: bool = PREFER_REALTIME) -> Dict:
        """
        Scan a single forex pair across all modules
        Uses real-time APIs for priority pairs if available
        """
        tf_config = TIMEFRAMES.get(timeframe, TIMEFRAMES['1h'])

        # Determine if we should use real-time for this pair
        use_realtime = prefer_realtime and (symbol in PRIORITY_PAIRS)

        # Fetch data
        df = self.data_fetcher.fetch_data(
            symbol, 
            tf_config['interval'], 
            tf_config['period'],
            prefer_realtime=use_realtime
        )

        if df is None or len(df) < 50:
            logger.warning(f"Insufficient data for {symbol}")
            return None

        # Check data quality
        source = df['data_source'].iloc[-1] if 'data_source' in df.columns else 'unknown'
        delay = df['data_delay_minutes'].iloc[-1] if 'data_delay_minutes' in df.columns else 15

        self.data_cache[symbol] = df

        signals = {
            'symbol': symbol,
            'timeframe': timeframe,
            'timestamp': datetime.now(),
            'price': df['close'].iloc[-1],
            'data_source': source,
            'data_delay_minutes': delay,
            'alerts': [],
            'analysis': {}
        }

        # MODULE 1: Support/Resistance Zones
        sr_data = self.sr_zones.analyze_all_scales(df, symbol)
        sr_events = self.sr_zones.check_zone_interactions(df, symbol)

        for event in sr_events:
            alert_key = f"{symbol}_sr_{event['type']}"
            if not self.is_cooldown_active(alert_key):
                signals['alerts'].append(event)
                self.set_cooldown(alert_key)

        signals['analysis']['sr_zones'] = sr_data

        # MODULE 2: Trailing Stop & Bias
        bias_transition = self.trailing_stop.detect_bias_transition(df, symbol)
        if bias_transition:
            alert_key = f"{symbol}_bias_transition"
            if not self.is_cooldown_active(alert_key):
                signals['alerts'].append(bias_transition)
                self.set_cooldown(alert_key)

        current_bias = self.trailing_stop.get_current_state(df, symbol)
        signals['analysis']['bias'] = current_bias

        # MODULE 3: Fractal Market Structures
        fractal_data = self.fractal.analyze_all_levels(df, symbol)

        for level, data in fractal_data.items():
            for event in data['events']:
                alert_key = f"{symbol}_fractal_{event['type']}_{level}"
                if not self.is_cooldown_active(alert_key):
                    signals['alerts'].append(event)
                    self.set_cooldown(alert_key)

        signals['analysis']['fractal'] = fractal_data

        # MODULE 4: Volume & Capital Flow
        volume_data = self.volume_flow.analyze_all(df, symbol)
        signals['analysis']['volume'] = volume_data

        extreme_vol = self.volume_flow.check_extreme_volume_alert(df, symbol)
        if extreme_vol:
            alert_key = f"{symbol}_extreme_volume"
            if not self.is_cooldown_active(alert_key):
                signals['alerts'].append(extreme_vol)
                self.set_cooldown(alert_key)

        # MODULE 5: Trend Dashboard
        dashboard = self.dashboard.generate_dashboard(df, symbol, volume_data)
        signals['analysis']['dashboard'] = dashboard

        # MODULE 6: Risk Zones
        risk_data = self.risk.analyze_risk(df, symbol, entry_price=0)
        signals['analysis']['risk'] = risk_data

        # Generate overall signal
        signals['overall_signal'] = self.generate_overall_signal(signals)

        return signals

    def generate_overall_signal(self, signals: Dict) -> Dict:
        """Generate overall buy/sell signal based on all modules"""
        analysis = signals['analysis']

        buy_score = 0
        sell_score = 0
        reasons = []

        # Check Bias (Module 2)
        if 'bias' in analysis:
            bias = analysis['bias']['bias']
            if 'Bullish' in bias and 'Potential' not in bias:
                buy_score += 3
                reasons.append("✅ Confirmed Bullish Bias")
            elif 'Bearish' in bias and 'Potential' not in bias:
                sell_score += 3
                reasons.append("✅ Confirmed Bearish Bias")
            elif 'Potential Bullish' in bias:
                buy_score += 1
                reasons.append("⚠️ Potential Bullish Shift")
            elif 'Potential Bearish' in bias:
                sell_score += 1
                reasons.append("⚠️ Potential Bearish Shift")

        # Check Fractal Structure (Module 3)
        if 'fractal' in analysis:
            for level, data in analysis['fractal'].items():
                for event in data['events']:
                    if event['type'] == 'BoS':
                        if event['direction'] == 'bullish':
                            buy_score += 2
                            reasons.append(f"🟢 {level.upper()} BoS Bullish")
                        else:
                            sell_score += 2
                            reasons.append(f"🔴 {level.upper()} BoS Bearish")
                    elif event['type'] == 'CHoCH':
                        if event['direction'] == 'bullish':
                            buy_score += 2
                            reasons.append(f"🟢 {level.upper()} CHoCH Bullish Reversal")
                        else:
                            sell_score += 2
                            reasons.append(f"🔴 {level.upper()} CHoCH Bearish Reversal")

        # Check Volume Flow (Module 4)
        if 'volume' in analysis:
            vol = analysis['volume']
            if 'Extreme' in vol.get('volume_class', '') or 'Very High' in vol.get('volume_class', ''):
                if buy_score > sell_score:
                    buy_score += 1
                    reasons.append("🔥 High Volume Confirming Bullish")
                elif sell_score > buy_score:
                    sell_score += 1
                    reasons.append("🔥 High Volume Confirming Bearish")

            if 'Bullish Divergence' in str(vol.get('cvd_divergence', '')):
                buy_score += 1
                reasons.append("🟢 CVD Bullish Divergence")
            elif 'Bearish Divergence' in str(vol.get('cvd_divergence', '')):
                sell_score += 1
                reasons.append("🔴 CVD Bearish Divergence")

        # Check Dashboard (Module 5)
        if 'dashboard' in analysis:
            interp = analysis['dashboard'].get('combined_interpretation', '')
            if 'Strong Longs' in interp:
                buy_score += 2
                reasons.append("💪 Dashboard: Strong Longs")
            elif 'Bearish Reversal' in interp:
                sell_score += 2
                reasons.append("🔴 Dashboard: Bearish Reversal")
            elif 'Bullish Divergence' in interp:
                buy_score += 1
                reasons.append("⚠️ Dashboard: Bullish Divergence")
            elif 'Fragile Rally' in interp:
                sell_score += 1
                reasons.append("⚠️ Dashboard: Fragile Rally")

        # Determine signal
        if buy_score >= 5 and buy_score > sell_score + 2:
            signal = "STRONG BUY 🟢🟢🟢"
            confidence = "High"
        elif buy_score >= 3 and buy_score > sell_score:
            signal = "BUY 🟢"
            confidence = "Moderate"
        elif sell_score >= 5 and sell_score > buy_score + 2:
            signal = "STRONG SELL 🔴🔴🔴"
            confidence = "High"
        elif sell_score >= 3 and sell_score > buy_score:
            signal = "SELL 🔴"
            confidence = "Moderate"
        elif buy_score > 0 or sell_score > 0:
            signal = "WAIT ⚪"
            confidence = "Low"
            reasons.append("Mixed signals - waiting for clarity")
        else:
            signal = "NO SIGNAL ⚪"
            confidence = "None"
            reasons.append("No confluence detected")

        return {
            'signal': signal,
            'confidence': confidence,
            'buy_score': buy_score,
            'sell_score': sell_score,
            'reasons': reasons
        }

    def scan_all_pairs(self, pairs: List[str] = None, timeframe: str = DEFAULT_TIMEFRAME) -> List[Dict]:
        """Scan all configured forex pairs"""
        if pairs is None:
            pairs = FOREX_PAIRS

        all_signals = []

        for symbol in pairs:
            try:
                signals = self.scan_pair(symbol, timeframe)
                if signals:
                    all_signals.append(signals)
            except Exception as e:
                logger.error(f"Error scanning {symbol}: {str(e)}")

        self.last_scan = datetime.now()
        return all_signals

    def get_top_opportunities(self, all_signals: List[Dict], top_n: int = 5) -> List[Dict]:
        """Get top trading opportunities based on signal strength"""
        scored = []

        for sig in all_signals:
            overall = sig.get('overall_signal', {})
            score = max(overall.get('buy_score', 0), overall.get('sell_score', 0))

            if score > 0:
                scored.append((score, sig))

        scored.sort(key=lambda x: x[0], reverse=True)

        return [sig for _, sig in scored[:top_n]]
