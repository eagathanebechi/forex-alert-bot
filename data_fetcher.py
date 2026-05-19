"""
Forex Data Fetcher Module - UPDATED with Real-Time Sources
Supports multiple data providers for best accuracy
"""
import yfinance as yf
import pandas as pd
import numpy as np
import requests
from typing import Dict, Optional, List
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class ForexDataFetcher:
    """Handles all forex data fetching with real-time capabilities"""

    def __init__(self, forexrate_api_key=None, alpha_vantage_key=None):
        self.cache = {}
        self.cache_timeout = 30  # seconds - shorter for more real-time feel
        self.forexrate_api_key = forexrate_api_key
        self.alpha_vantage_key = alpha_vantage_key

        # Map Yahoo symbols to standard pair names
        self.symbol_map = {
            "GBPJPY=X": "GBP/JPY",
            "GBPUSD=X": "GBP/USD", 
            "USDJPY=X": "USD/JPY",
            "EURUSD=X": "EUR/USD",
            "AUDUSD=X": "AUD/USD",
            "USDCAD=X": "USD/CAD",
            "EURGBP=X": "EUR/GBP",
            "NZDUSD=X": "NZD/USD",
            "USDCHF=X": "USD/CHF",
            "EURJPY=X": "EUR/JPY",
            "GBPAUD=X": "GBP/AUD",
            "GBPCAD=X": "GBP/CAD",
            "GBPNZD=X": "GBP/NZD",
            "GBPCHF=X": "GBP/CHF",
            "EURAUD=X": "EUR/AUD",
            "EURCAD=X": "EUR/CAD",
            "EURNZD=X": "EUR/NZD",
            "EURCHF=X": "EUR/CHF",
            "AUDJPY=X": "AUD/JPY",
            "CADJPY=X": "CAD/JPY",
            "NZDJPY=X": "NZD/JPY",
            "CHFJPY=X": "CHF/JPY",
            "AUDCAD=X": "AUD/CAD",
            "AUDNZD=X": "AUD/NZD",
            "AUDCHF=X": "AUD/CHF",
            "CADCHF=X": "CAD/CHF",
            "NZDCAD=X": "NZD/CAD",
            "NZDCHF=X": "NZD/CHF"
        }

    def fetch_from_yfinance(self, symbol: str, interval: str = "1h", period: str = "15d") -> Optional[pd.DataFrame]:
        """
        Fetch from Yahoo Finance (FREE but delayed ~15-30 min)
        Best for: Swing trading (1h, 4h, 1d timeframes)
        """
        try:
            ticker = yf.Ticker(symbol)
            df = ticker.history(period=period, interval=interval)

            if df.empty:
                return None

            df.columns = [col.lower().replace(' ', '_') for col in df.columns]
            df = df.dropna()
            df['symbol'] = symbol
            df['data_source'] = 'yfinance_delayed'
            df['data_delay_minutes'] = 15  # Estimated delay

            logger.info(f"[YFinance] Fetched {len(df)} bars for {symbol} ({interval}) - DELAYED ~15min")
            return df

        except Exception as e:
            logger.error(f"[YFinance] Error fetching {symbol}: {str(e)}")
            return None

    def fetch_from_forexrateapi(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch from ForexRateAPI (FREE tier - real-time but limited)
        Sign up: https://forexrateapi.com
        Free tier: No credit card, limited requests
        """
        if not self.forexrate_api_key:
            return None

        try:
            pair = self.symbol_map.get(symbol, symbol.replace("=X", ""))
            base, quote = pair.split("/")

            url = f"https://api.forexrateapi.com/v1/latest"
            params = {
                "api_key": self.forexrate_api_key,
                "base": base,
                "symbols": quote
            }

            response = requests.get(url, params=params, timeout=10)

            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    rate = data["rates"].get(quote)
                    timestamp = data.get("timestamp", datetime.now().timestamp())

                    df = pd.DataFrame({
                        'open': [rate],
                        'high': [rate],
                        'low': [rate],
                        'close': [rate],
                        'volume': [0],
                        'symbol': [symbol],
                        'data_source': ['forexrateapi_realtime'],
                        'data_delay_minutes': [0],
                        'timestamp': [pd.Timestamp.fromtimestamp(timestamp)]
                    })
                    df.set_index('timestamp', inplace=True)
                    return df

            logger.warning(f"[ForexRateAPI] Failed for {symbol}: {response.status_code}")
            return None

        except Exception as e:
            logger.error(f"[ForexRateAPI] Error: {str(e)}")
            return None

    def fetch_from_alphavantage(self, symbol: str, interval: str = "1h") -> Optional[pd.DataFrame]:
        """
        Fetch from Alpha Vantage (FREE tier - 25 requests/day)
        Sign up: https://alphavantage.co
        Free tier: 25 requests/day (enough for 1-2 pairs)
        """
        if not self.alpha_vantage_key:
            return None

        try:
            pair = self.symbol_map.get(symbol, symbol.replace("=X", ""))
            from_sym, to_sym = pair.split("/")

            av_interval = "60min" if interval == "1h" else interval

            url = "https://www.alphavantage.co/query"
            params = {
                "function": "FX_INTRADAY",
                "from_symbol": from_sym,
                "to_symbol": to_sym,
                "interval": av_interval,
                "apikey": self.alpha_vantage_key
            }

            response = requests.get(url, params=params, timeout=15)

            if response.status_code == 200:
                data = response.json()

                if "Error Message" in data:
                    logger.warning(f"[AlphaVantage] API error: {data['Error Message']}")
                    return None

                time_series_key = f"Time Series FX ({av_interval})"
                if time_series_key not in data:
                    logger.warning(f"[AlphaVantage] No data for {symbol}")
                    return None

                ts_data = data[time_series_key]

                records = []
                for timestamp, values in ts_data.items():
                    records.append({
                        'timestamp': pd.Timestamp(timestamp),
                        'open': float(values['1. open']),
                        'high': float(values['2. high']),
                        'low': float(values['3. low']),
                        'close': float(values['4. close']),
                        'volume': 0
                    })

                df = pd.DataFrame(records)
                df.set_index('timestamp', inplace=True)
                df.sort_index(inplace=True)
                df['symbol'] = symbol
                df['data_source'] = 'alphavantage_realtime'
                df['data_delay_minutes'] = 0

                logger.info(f"[AlphaVantage] Fetched {len(df)} bars for {symbol} - REAL-TIME")
                return df

        except Exception as e:
            logger.error(f"[AlphaVantage] Error: {str(e)}")
            return None

    def fetch_data(self, symbol: str, interval: str = "1h", period: str = "15d", 
                   prefer_realtime: bool = False) -> Optional[pd.DataFrame]:
        """
        Smart data fetcher - tries real-time sources first, falls back to delayed
        """
        if prefer_realtime:
            df = self.fetch_from_alphavantage(symbol, interval)
            if df is not None and len(df) > 0:
                return df

            df = self.fetch_from_forexrateapi(symbol)
            if df is not None:
                return df

        df = self.fetch_from_yfinance(symbol, interval, period)
        return df

    def fetch_multiple(self, symbols: List[str], interval: str = "1h", 
                       period: str = "15d", prefer_realtime: bool = False) -> Dict[str, pd.DataFrame]:
        """Fetch data for multiple symbols"""
        results = {}
        for symbol in symbols:
            df = self.fetch_data(symbol, interval, period, prefer_realtime)
            if df is not None:
                results[symbol] = df
        return results

    def get_current_price(self, symbol: str) -> Optional[float]:
        """Get current price - tries real-time first"""
        if self.forexrate_api_key:
            df = self.fetch_from_forexrateapi(symbol)
            if df is not None:
                return df['close'].iloc[-1]

        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            return info.get('regularMarketPrice') or info.get('previousClose')
        except:
            return None

    def get_data_quality_report(self, symbol: str) -> Dict:
        """Report on data quality and delay for a symbol"""
        df = self.fetch_data(symbol, prefer_realtime=True)

        if df is None:
            return {
                'symbol': symbol,
                'status': 'UNAVAILABLE',
                'delay_minutes': None,
                'source': None,
                'recommendation': 'Check API keys or try again later'
            }

        source = df['data_source'].iloc[-1] if 'data_source' in df.columns else 'unknown'
        delay = df['data_delay_minutes'].iloc[-1] if 'data_delay_minutes' in df.columns else 15

        if delay == 0:
            status = 'REAL-TIME ✅'
            rec = 'Perfect for all timeframes including scalping'
        elif delay <= 5:
            status = 'NEAR REAL-TIME ⚡'
            rec = 'Good for 15m+ timeframes'
        elif delay <= 15:
            status = 'DELAYED ⚠️'
            rec = 'Suitable for 1h+ swing trading'
        else:
            status = 'HEAVILY DELAYED ❌'
            rec = 'Only for 4h+ or daily analysis'

        return {
            'symbol': symbol,
            'status': status,
            'delay_minutes': delay,
            'source': source,
            'last_update': df.index[-1] if len(df) > 0 else None,
            'recommendation': rec
        }
