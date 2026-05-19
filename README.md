# 🤖 Forex Alert Bot

A comprehensive 6-module forex trading alert system delivered via Telegram.

## Features

### 6 Trading Modules

1. **Support & Resistance Zones** - Multi-scale dynamic zones (Micro, Minor, Major, Macro)
2. **Trailing Stop & Bias** - Multi-layered trailing stop with bias states and volume context
3. **Fractal Market Structures** - BoS and CHoCH detection across 4 fractal levels
4. **Volume & Capital Flow** - Volume Activity Meter, CVD, and Open Interest analysis
5. **Trend Snapshot Dashboard** - Synthesized trend, flow, and positioning assessment
6. **Leverage Risk Zones** - Estimated liquidation levels for risk management

### Commands
- `/scan` - Scan all 28 pairs for signals
- `/signal <PAIR>` - Detailed analysis (e.g., `/signal GBPJPY`)
- `/top` - Top 5 strongest signals
- `/dashboard` - Market dashboard
- `/risk <PAIR>` - Risk zones
- `/settings` - Configure preferences
- `/help` - Full help guide

## Setup

### 1. Get Telegram Bot Token
1. Message [@BotFather](https://t.me/BotFather) on Telegram
2. Create a new bot with `/newbot`
3. Copy the token

### 2. Configure
```bash
cp .env.example .env
# Edit .env and add your TELEGRAM_BOT_TOKEN
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run
```bash
python main.py
```

## Deployment (Free Options)

### Option A: Render (Recommended)
1. Create free account at [render.com](https://render.com)
2. Connect your GitHub repo
3. Create Web Service
4. Set environment variables
5. Deploy

### Option B: PythonAnywhere
1. Create free account at [pythonanywhere.com](https://pythonanywhere.com)
2. Upload files
3. Configure virtual environment
4. Run as scheduled task

### Option C: Railway
1. Create account at [railway.app](https://railway.app)
2. Deploy from GitHub
3. Set environment variables

## Monitored Pairs
- GBPJPY, GBPUSD, USDJPY, EURUSD
- AUDUSD, USDCAD, EURGBP, NZDUSD
- And 20 more major/minor pairs

## Alert Logic
A strong signal requires:
- Structure alignment (S/R zones + Fractal structures)
- Bias confirmation (Trailing stop direction)
- Flow validation (Volume + CVD alignment)

## Disclaimer
This bot is for educational purposes. Always do your own analysis and manage risk appropriately.
