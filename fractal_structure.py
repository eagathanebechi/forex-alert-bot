"""
MODULE 3: Fractal Market Structures
Detects BoS and CHoCH across Micro, Minor, Major, Macro levels
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

class FractalStructure:
    """
    Break of Structure (BoS) and Change of Character (CHoCH) detection
    Across four fractal levels with sweep validation
    """

    def __init__(self, settings: Dict):
        self.settings = settings
        self.structure_history = {}  # symbol -> level -> events
        self.swing_points = {}  # symbol -> level -> swings

    def find_fractal_swings(self, df: pd.DataFrame, length: int) -> Dict[str, List[Dict]]:
        """
        Find swing points using pure price action
        Returns Higher Highs, Higher Lows, Lower Highs, Lower Lows
        """
        highs = df['high'].values
        lows = df['low'].values
        closes = df['close'].values

        swings = {
            'HH': [],  # Higher Highs
            'HL': [],  # Higher Lows
            'LH': [],  # Lower Highs
            'LL': []   # Lower Lows
        }

        # Find local extrema
        extrema = []
        for i in range(length, len(df) - length):
            is_high = all(highs[i] >= highs[i-j] for j in range(1, length+1)) and \
                     all(highs[i] >= highs[i+j] for j in range(1, length+1))
            is_low = all(lows[i] <= lows[i-j] for j in range(1, length+1)) and \
                    all(lows[i] <= lows[i+j] for j in range(1, length+1))

            if is_high:
                extrema.append({'index': i, 'type': 'high', 'price': highs[i]})
            elif is_low:
                extrema.append({'index': i, 'type': 'low', 'price': lows[i]})

        # Classify swings
        if len(extrema) < 2:
            return swings

        for i in range(1, len(extrema)):
            prev = extrema[i-1]
            curr = extrema[i]

            if prev['type'] == 'low' and curr['type'] == 'high':
                if curr['price'] > prev['price']:
                    swings['HH'].append(curr)
                else:
                    swings['LH'].append(curr)
            elif prev['type'] == 'high' and curr['type'] == 'low':
                if curr['price'] > prev['price']:
                    swings['HL'].append(curr)
                else:
                    swings['LL'].append(curr)

        return swings

    def calculate_atr(self, df: pd.DataFrame, period: int = 14) -> float:
        """Calculate ATR for validation buffer"""
        high = df['high']
        low = df['low']
        close = df['close']

        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))

        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean().iloc[-1]

        return atr if not np.isnan(atr) else 0.0001

    def detect_structure_break(self, df: pd.DataFrame, swings: Dict, 
                               level: str, trend: str) -> List[Dict]:
        """
        Detect BoS and CHoCH events
        trend: 'uptrend' or 'downtrend'
        """
        events = []
        current_price = df['close'].iloc[-1]
        current_high = df['high'].iloc[-1]
        current_low = df['low'].iloc[-1]

        atr = self.calculate_atr(df)
        multiplier = self.settings.get(f'atr_multiplier_{level}', 1.0)
        buffer = atr * multiplier

        if trend == 'uptrend':
            # BoS: Price breaks above previous HH
            for hh in swings['HH']:
                if current_price > hh['price'] + buffer:
                    # Validate break (close above for 2+ bars)
                    if self.validate_break(df, hh['price'], 'above'):
                        events.append({
                            'type': 'BoS',
                            'level': level,
                            'direction': 'bullish',
                            'price': current_price,
                            'structure_price': hh['price'],
                            'message': f"🟢 {level.upper()} BoS: Uptrend Continuation above {hh['price']:.5f}"
                        })
                    else:
                        events.append({
                            'type': 'Liquidity_Sweep',
                            'level': level,
                            'direction': 'bullish',
                            'price': current_price,
                            'structure_price': hh['price'],
                            'message': f"⚠️ {level.upper()} Liquidity Sweep at {hh['price']:.5f} (Failed Break)"
                        })

            # CHoCH: Price breaks below previous HL
            for hl in swings['HL']:
                if current_price < hl['price'] - buffer:
                    if self.validate_break(df, hl['price'], 'below'):
                        events.append({
                            'type': 'CHoCH',
                            'level': level,
                            'direction': 'bearish',
                            'price': current_price,
                            'structure_price': hl['price'],
                            'message': f"🔴 {level.upper()} CHoCH: Uptrend Reversal below {hl['price']:.5f}"
                        })

        else:  # downtrend
            # BoS: Price breaks below previous LL
            for ll in swings['LL']:
                if current_price < ll['price'] - buffer:
                    if self.validate_break(df, ll['price'], 'below'):
                        events.append({
                            'type': 'BoS',
                            'level': level,
                            'direction': 'bearish',
                            'price': current_price,
                            'structure_price': ll['price'],
                            'message': f"🔴 {level.upper()} BoS: Downtrend Continuation below {ll['price']:.5f}"
                        })
                    else:
                        events.append({
                            'type': 'Liquidity_Sweep',
                            'level': level,
                            'direction': 'bearish',
                            'price': current_price,
                            'structure_price': ll['price'],
                            'message': f"⚠️ {level.upper()} Liquidity Sweep at {ll['price']:.5f} (Failed Break)"
                        })

            # CHoCH: Price breaks above previous LH
            for lh in swings['LH']:
                if current_price > lh['price'] + buffer:
                    if self.validate_break(df, lh['price'], 'above'):
                        events.append({
                            'type': 'CHoCH',
                            'level': level,
                            'direction': 'bullish',
                            'price': current_price,
                            'structure_price': lh['price'],
                            'message': f"🟢 {level.upper()} CHoCH: Downtrend Reversal above {lh['price']:.5f}"
                        })

        return events

    def validate_break(self, df: pd.DataFrame, level: float, direction: str) -> bool:
        """
        Validate if break is sustained or just a sweep
        Returns True if validated break, False if sweep
        """
        if not self.settings.get('validate_breaks', True):
            return True

        # Check last 3 bars for sustained break
        recent_closes = df['close'].iloc[-3:].values

        if direction == 'above':
            sustained = sum(1 for c in recent_closes if c > level) >= 2
        else:
            sustained = sum(1 for c in recent_closes if c < level) >= 2

        return sustained

    def determine_trend(self, df: pd.DataFrame, level: str) -> str:
        """Determine current trend based on fractal structure"""
        length = self.settings.get(f'{level}_swing_length', 10)
        swings = self.find_fractal_swings(df, length)

        hh_count = len(swings['HH'])
        hl_count = len(swings['HL'])
        lh_count = len(swings['LH'])
        ll_count = len(swings['LL'])

        # Simple trend determination
        bullish_points = hh_count + hl_count
        bearish_points = lh_count + ll_count

        if bullish_points > bearish_points * 1.5:
            return 'uptrend'
        elif bearish_points > bullish_points * 1.5:
            return 'downtrend'
        else:
            return 'ranging'

    def analyze_all_levels(self, df: pd.DataFrame, symbol: str) -> Dict[str, List[Dict]]:
        """Analyze all fractal levels"""
        levels = {
            'micro': self.settings['micro_swing_length'],
            'minor': self.settings['minor_swing_length'],
            'major': self.settings['major_swing_length'],
            'macro': self.settings['macro_swing_length']
        }

        all_events = {}

        for level_name, length in levels.items():
            swings = self.find_fractal_swings(df, length)
            trend = self.determine_trend(df, level_name)

            events = self.detect_structure_break(df, swings, level_name, trend)

            all_events[level_name] = {
                'events': events,
                'swings': swings,
                'trend': trend
            }

        if symbol not in self.structure_history:
            self.structure_history[symbol] = {}
        self.structure_history[symbol] = all_events

        return all_events

    def get_dashboard_data(self, symbol: str, max_events: int = 10) -> List[Dict]:
        """Get recent events for dashboard display"""
        if symbol not in self.structure_history:
            return []

        all_events = []
        for level, data in self.structure_history[symbol].items():
            for event in data['events']:
                event['timestamp'] = pd.Timestamp.now()
                all_events.append(event)

        # Sort by timestamp (most recent first)
        all_events.sort(key=lambda x: x.get('timestamp', pd.Timestamp.now()), reverse=True)

        return all_events[:max_events]
