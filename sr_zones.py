"""
MODULE 1: Support & Resistance Zones
Multi-scale dynamic S/R zones from pure price action
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Optional
import logging

logger = logging.getLogger(__name__)

class SRZones:
    """
    Dynamic Support/Resistance Zones across Micro, Minor, Major, Macro scales
    Derived from Order Blocks and Breaker Blocks via pure price action
    """

    def __init__(self, settings: Dict):
        self.settings = settings
        self.zones = {}  # symbol -> {scale -> zones}
        self.broken_zones = {}  # Track broken zones for flip logic

    def find_swing_points(self, df: pd.DataFrame, length: int) -> Tuple[List[int], List[int]]:
        """
        Find swing highs and lows using pure price action (no fixed lookback)
        Uses rolling window to detect local extrema
        """
        highs = df['high'].values
        lows = df['low'].values

        swing_highs = []
        swing_lows = []

        for i in range(length, len(df) - length):
            # Swing High: higher than length bars before and after
            if all(highs[i] >= highs[i-j] for j in range(1, length+1)) and \
               all(highs[i] >= highs[i+j] for j in range(1, length+1)):
                swing_highs.append(i)

            # Swing Low: lower than length bars before and after
            if all(lows[i] <= lows[i-j] for j in range(1, length+1)) and \
               all(lows[i] <= lows[i+j] for j in range(1, length+1)):
                swing_lows.append(i)

        return swing_highs, swing_lows

    def identify_order_blocks(self, df: pd.DataFrame, swing_highs: List[int], 
                             swing_lows: List[int]) -> Tuple[List[Dict], List[Dict]]:
        """
        Identify Order Blocks (bullish and bearish) from swing points
        Bullish OB: Last down candle before strong bullish move
        Bearish OB: Last up candle before strong bearish move
        """
        bullish_obs = []
        bearish_obs = []

        closes = df['close'].values
        opens = df['open'].values
        highs = df['high'].values
        lows = df['low'].values

        # Find bullish order blocks (support)
        for i in range(1, len(df)):
            if closes[i] > opens[i] and closes[i] > closes[i-1]:  # Bullish candle after previous
                # Look back for the last bearish candle before this move
                for j in range(i-1, max(0, i-5), -1):
                    if closes[j] < opens[j]:  # Bearish candle
                        ob = {
                            'index': j,
                            'high': highs[j],
                            'low': lows[j],
                            'open': opens[j],
                            'close': closes[j],
                            'type': 'bullish_ob'
                        }
                        bullish_obs.append(ob)
                        break

        # Find bearish order blocks (resistance)
        for i in range(1, len(df)):
            if closes[i] < opens[i] and closes[i] < closes[i-1]:  # Bearish candle after previous
                for j in range(i-1, max(0, i-5), -1):
                    if closes[j] > opens[j]:  # Bullish candle
                        ob = {
                            'index': j,
                            'high': highs[j],
                            'low': lows[j],
                            'open': opens[j],
                            'close': closes[j],
                            'type': 'bearish_ob'
                        }
                        bearish_obs.append(ob)
                        break

        return bullish_obs, bearish_obs

    def create_zones(self, df: pd.DataFrame, obs: List[Dict], zone_type: str) -> List[Dict]:
        """Create S/R zones from order blocks with dynamic adaptation"""
        zones = []
        atr = self.calculate_atr(df, 14)

        for ob in obs:
            # Zone extends from OB high/low with ATR-based buffer
            if zone_type == 'support':
                zone_high = ob['high'] + atr * 0.1
                zone_low = ob['low'] - atr * 0.2
            else:
                zone_high = ob['high'] + atr * 0.2
                zone_low = ob['low'] - atr * 0.1

            zone = {
                'type': zone_type,
                'high': zone_high,
                'low': zone_low,
                'mid': (zone_high + zone_low) / 2,
                'source_index': ob['index'],
                'strength': 1,
                'broken': False,
                'flipped': False,
                'proximity_line': zone_high + atr * self.settings['proximity_multiplier'] if zone_type == 'support' 
                                 else zone_low - atr * self.settings['proximity_multiplier']
            }
            zones.append(zone)

        # Merge overlapping zones
        zones = self.merge_zones(zones)
        return zones

    def merge_zones(self, zones: List[Dict]) -> List[Dict]:
        """Merge zones that are too close to each other"""
        if not zones:
            return zones

        # Sort by mid price
        zones.sort(key=lambda x: x['mid'])
        merged = [zones[0]]

        for zone in zones[1:]:
            last = merged[-1]
            # Calculate overlap percentage
            overlap = min(zone['high'], last['high']) - max(zone['low'], last['low'])
            zone_height = zone['high'] - zone['low']

            if overlap > 0 and overlap / zone_height > self.settings['zone_merge_threshold']:
                # Merge zones
                last['high'] = max(last['high'], zone['high'])
                last['low'] = min(last['low'], zone['low'])
                last['mid'] = (last['high'] + last['low']) / 2
                last['strength'] += 1
            else:
                merged.append(zone)

        return merged

    def calculate_atr(self, df: pd.DataFrame, period: int = 14) -> float:
        """Calculate Average True Range"""
        high = df['high']
        low = df['low']
        close = df['close']

        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))

        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean().iloc[-1]

        return atr if not np.isnan(atr) else (high.max() - low.min()) * 0.01

    def analyze_all_scales(self, df: pd.DataFrame, symbol: str) -> Dict[str, List[Dict]]:
        """Analyze all structural scales"""
        scales = {
            'micro': self.settings['micro_lookback'],
            'minor': self.settings['minor_lookback'],
            'major': self.settings['major_lookback'],
            'macro': self.settings['macro_lookback']
        }

        all_zones = {}

        for scale_name, length in scales.items():
            swing_highs, swing_lows = self.find_swing_points(df, max(3, length // 10))
            bullish_obs, bearish_obs = self.identify_order_blocks(df, swing_highs, swing_lows)

            support_zones = self.create_zones(df, bullish_obs, 'support')
            resistance_zones = self.create_zones(df, bearish_obs, 'resistance')

            all_zones[scale_name] = {
                'support': support_zones,
                'resistance': resistance_zones,
                'swing_highs': swing_highs,
                'swing_lows': swing_lows
            }

        self.zones[symbol] = all_zones
        return all_zones

    def check_zone_interactions(self, df: pd.DataFrame, symbol: str) -> List[Dict]:
        """
        Check current price against all zones and generate signals
        Returns list of interaction events
        """
        if symbol not in self.zones:
            return []

        current_price = df['close'].iloc[-1]
        prev_price = df['close'].iloc[-2] if len(df) > 1 else current_price
        current_high = df['high'].iloc[-1]
        current_low = df['low'].iloc[-1]

        events = []

        for scale_name, scale_data in self.zones[symbol].items():
            for zone_type in ['support', 'resistance']:
                for zone in scale_data[zone_type]:
                    if zone['broken'] and not zone['flipped']:
                        continue

                    # Check zone break
                    if zone_type == 'support':
                        if current_price < zone['low'] and prev_price >= zone['low']:
                            zone['broken'] = True
                            zone['flipped'] = True
                            zone['type'] = 'resistance'  # Flip to resistance
                            events.append({
                                'type': 'zone_break',
                                'scale': scale_name,
                                'zone_type': 'support_broken',
                                'price': current_price,
                                'zone_level': zone['mid'],
                                'message': f"🔴 {scale_name.upper()} Support BROKEN → Resistance at {zone['mid']:.5f}"
                            })
                    else:
                        if current_price > zone['high'] and prev_price <= zone['high']:
                            zone['broken'] = True
                            zone['flipped'] = True
                            zone['type'] = 'support'  # Flip to support
                            events.append({
                                'type': 'zone_break',
                                'scale': scale_name,
                                'zone_type': 'resistance_broken',
                                'price': current_price,
                                'zone_level': zone['mid'],
                                'message': f"🟢 {scale_name.upper()} Resistance BROKEN → Support at {zone['mid']:.5f}"
                            })

                    # Check rejection (price enters zone but closes outside)
                    if not zone['broken']:
                        if zone['low'] <= current_price <= zone['high']:
                            if zone_type == 'support' and current_price > df['open'].iloc[-1]:
                                events.append({
                                    'type': 'rejection',
                                    'scale': scale_name,
                                    'zone_type': zone_type,
                                    'price': current_price,
                                    'zone_level': zone['mid'],
                                    'message': f"🟢 {scale_name.upper()} Support Rejection at {zone['mid']:.5f}"
                                })
                            elif zone_type == 'resistance' and current_price < df['open'].iloc[-1]:
                                events.append({
                                    'type': 'rejection',
                                    'scale': scale_name,
                                    'zone_type': zone_type,
                                    'price': current_price,
                                    'zone_level': zone['mid'],
                                    'message': f"🔴 {scale_name.upper()} Resistance Rejection at {zone['mid']:.5f}"
                                })

                    # Check proximity line
                    if not zone['broken']:
                        prox = zone.get('proximity_line')
                        if prox:
                            if zone_type == 'support' and current_price <= prox and prev_price > prox:
                                events.append({
                                    'type': 'proximity',
                                    'scale': scale_name,
                                    'zone_type': zone_type,
                                    'price': current_price,
                                    'zone_level': zone['mid'],
                                    'message': f"⚠️ {scale_name.upper()} Approaching Support Zone at {zone['mid']:.5f}"
                                })
                            elif zone_type == 'resistance' and current_price >= prox and prev_price < prox:
                                events.append({
                                    'type': 'proximity',
                                    'scale': scale_name,
                                    'zone_type': zone_type,
                                    'price': current_price,
                                    'zone_level': zone['mid'],
                                    'message': f"⚠️ {scale_name.upper()} Approaching Resistance Zone at {zone['mid']:.5f}"
                                })

        return events
