"""
MODULE 6: Leverage Risk Zones
Calculates estimated liquidation levels for long and short positions
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

class RiskZones:
    """
    Calculate and display estimated liquidation levels
    Based on leverage, entry price, and maintenance margin rate
    """

    def __init__(self, settings: Dict):
        self.settings = settings

    def calculate_liquidation_price(self, entry_price: float, leverage: float, 
                                   maintenance_margin_rate: float, 
                                   position_type: str = 'long') -> float:
        """
        Calculate estimated liquidation price

        Formula (isolated margin, full allocation):
        Liquidation Price = Entry Price * (1 ± 1/Leverage ± Maintenance Margin Rate)

        For long: minus
        For short: plus
        """
        if leverage <= 0 or entry_price <= 0:
            return 0

        mm_rate = maintenance_margin_rate / 100  # Convert from percentage

        if position_type == 'long':
            liq_price = entry_price * (1 - 1/leverage - mm_rate)
        else:  # short
            liq_price = entry_price * (1 + 1/leverage + mm_rate)

        return liq_price

    def calculate_margin_call_price(self, entry_price: float, leverage: float,
                                    maintenance_margin_rate: float,
                                    position_type: str = 'long',
                                    buffer: float = 0.25) -> float:
        """
        Calculate margin call warning level
        Buffer: percentage before liquidation (default 25%)
        """
        liq_price = self.calculate_liquidation_price(entry_price, leverage, 
                                                      maintenance_margin_rate, position_type)

        if position_type == 'long':
            # Margin call between entry and liquidation
            margin_call = entry_price - (entry_price - liq_price) * (1 - buffer)
        else:
            margin_call = entry_price + (liq_price - entry_price) * (1 - buffer)

        return margin_call

    def calculate_roi(self, current_price: float, entry_price: float, 
                      leverage: float, position_type: str = 'long') -> float:
        """Calculate current ROI at given leverage"""
        if entry_price == 0:
            return 0

        price_change = (current_price - entry_price) / entry_price

        if position_type == 'short':
            price_change = -price_change

        roi = price_change * leverage * 100  # As percentage
        return roi

    def analyze_risk(self, df: pd.DataFrame, symbol: str,
                     entry_price: float = 0, leverage: float = None,
                     maintenance_margin: float = None) -> Dict:
        """
        Analyze risk zones for a symbol
        If entry_price is 0, use current close price
        """
        current_price = df['close'].iloc[-1]

        if entry_price == 0:
            entry_price = current_price

        if leverage is None:
            leverage = self.settings['default_leverage']

        if maintenance_margin is None:
            maintenance_margin = self.settings['default_maintenance_margin']

        # Calculate liquidation levels
        long_liq = self.calculate_liquidation_price(entry_price, leverage, 
                                                      maintenance_margin, 'long')
        short_liq = self.calculate_liquidation_price(entry_price, leverage,
                                                      maintenance_margin, 'short')

        # Calculate margin call levels
        long_mc = self.calculate_margin_call_price(entry_price, leverage,
                                                    maintenance_margin, 'long')
        short_mc = self.calculate_margin_call_price(entry_price, leverage,
                                                     maintenance_margin, 'short')

        # Calculate distances
        long_distance = ((current_price - long_liq) / current_price) * 100
        short_distance = ((short_liq - current_price) / current_price) * 100

        # Calculate ROI if entry price specified
        long_roi = self.calculate_roi(current_price, entry_price, leverage, 'long')
        short_roi = self.calculate_roi(current_price, entry_price, leverage, 'short')

        risk_data = {
            'symbol': symbol,
            'current_price': current_price,
            'entry_price': entry_price,
            'leverage': leverage,
            'maintenance_margin': maintenance_margin,
            'long': {
                'liquidation': long_liq,
                'margin_call': long_mc,
                'distance_pct': long_distance,
                'roi': long_roi
            },
            'short': {
                'liquidation': short_liq,
                'margin_call': short_mc,
                'distance_pct': short_distance,
                'roi': short_roi
            }
        }

        return risk_data

    def format_risk_message(self, risk_data: Dict, has_entry: bool = False) -> str:
        """Format risk zones for Telegram message"""
        r = risk_data

        if not has_entry:
            # No entry price set - show neutral levels
            msg = f"""
🛡️ *RISK ZONES: {r['symbol']}*
💰 Current: {r['current_price']:.5f}
⚙️ Leverage: {r['leverage']}x

*📉 LONG RISK*
`Liquidation: `{r['long']['liquidation']:.5f} ({r['long']['distance_pct']:.2f}% away)
`Margin Call:  `{r['long']['margin_call']:.5f}

*📈 SHORT RISK*
`Liquidation: `{r['short']['liquidation']:.5f} ({r['short']['distance_pct']:.2f}% away)
`Margin Call:  `{r['short']['margin_call']:.5f}
"""
        else:
            # Entry price set - show colored levels
            long_color = "🟢" if r['long']['roi'] > 0 else "🔴"
            short_color = "🟢" if r['short']['roi'] > 0 else "🔴"

            msg = f"""
🛡️ *RISK ZONES: {r['symbol']}*
💰 Entry: {r['entry_price']:.5f} | Current: {r['current_price']:.5f}
⚙️ Leverage: {r['leverage']}x | MM: {r['maintenance_margin']}%

{long_color} *LONG POSITION*
`ROI:         `{r['long']['roi']:+.2f}%
`Liquidation: `{r['long']['liquidation']:.5f}
`Margin Call:  `{r['long']['margin_call']:.5f}

{short_color} *SHORT POSITION*
`ROI:         `{r['short']['roi']:+.2f}%
`Liquidation: `{r['short']['liquidation']:.5f}
`Margin Call:  `{r['short']['margin_call']:.5f}
"""

        return msg
