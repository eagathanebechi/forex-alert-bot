# 🚀 FOREX ALERT BOT - COMPLETE DEPLOYMENT GUIDE

## FOR PHONE-ONLY USERS (No TradingView Premium)

This guide will get your bot running 24/7 for FREE.

---

## STEP 1: CREATE YOUR TELEGRAM BOT (5 minutes)

1. Open Telegram on your phone
2. Search for **@BotFather**
3. Tap **Start**, then send: `/newbot`
4. Name your bot (e.g., "MyForexAlerts")
5. Choose a username (must end in "bot", e.g., "myforexalert_bot")
6. **COPY THE TOKEN** (looks like: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)
7. Save this token somewhere safe!

### Get Your Chat ID:
1. Search for **@userinfobot** on Telegram
2. Tap **Start**
3. It will show your Chat ID (e.g., `123456789`)
4. Save this too!

---

## STEP 2: DEPLOY FOR FREE (Choose ONE option)

### OPTION A: RENDER.COM (Easiest - Recommended)

**Why Render?**
- ✅ Completely FREE tier available
- ✅ No credit card required
- ✅ Runs 24/7 automatically
- ✅ Easy GitHub integration

**Steps:**
1. Go to [render.com](https://render.com) on your phone browser
2. Sign up with GitHub account (or email)
3. Create a **New Web Service**
4. Connect your GitHub repository (upload the bot files first)
5. Configure:
   - **Environment**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python main.py`
6. Add Environment Variables:
   - `TELEGRAM_BOT_TOKEN` = your token from Step 1
   - `TELEGRAM_CHAT_ID` = your chat ID from Step 1
7. Click **Create Web Service**
8. Done! Bot runs 24/7

---

### OPTION B: PYTHONANYWHERE (Alternative)

**Why PythonAnywhere?**
- ✅ Free tier available
- ✅ Good for beginners
- ✅ Runs scheduled tasks

**Steps:**
1. Go to [pythonanywhere.com](https://pythonanywhere.com)
2. Create free account
3. Upload all bot files via "Files" tab
4. Open "Consoles" → "Bash"
5. Run:
   ```
   pip install -r requirements.txt
   ```
6. Go to "Tasks" tab
7. Create scheduled task:
   ```
   python /home/yourusername/forex_alert_bot/main.py
   ```
8. Set to run daily (free tier limitation)

---

### OPTION C: RAILWAY.APP (Modern)

**Why Railway?**
- ✅ $5 free credit monthly
- ✅ Very easy deployment
- ✅ Good for small projects

**Steps:**
1. Go to [railway.app](https://railway.app)
2. Sign up with GitHub
3. Create New Project → Deploy from GitHub repo
4. Add environment variables
5. Deploy

---

## STEP 3: USING YOUR BOT

Once deployed, open your bot on Telegram:

### Basic Commands:
- `/start` - Welcome message
- `/scan` - Scan all 28 pairs NOW
- `/signal GBPJPY` - Analyze specific pair
- `/top` - Show top 5 opportunities
- `/dashboard` - Market overview
- `/risk GBPJPY` - Risk zones
- `/help` - Full command list

### How Alerts Work:
- Bot scans every 15 minutes automatically
- When 3+ modules align (Structure + Bias + Flow), you get an alert
- Alerts include: Signal type, confidence, price, reasons

---

## STEP 4: UNDERSTANDING SIGNALS

### Signal Strength:
- **STRONG BUY/SELL** (3+ modules aligned) → High confidence
- **BUY/SELL** (2 modules aligned) → Moderate confidence  
- **WAIT** (mixed signals) → Stay out
- **NO SIGNAL** → Market ranging

### What Each Module Does:
1. **S/R Zones** → Where price might reverse
2. **Bias** → Which direction has momentum
3. **Fractal** → Trend continuation or reversal
4. **Volume** → Is the move backed by money?
5. **Dashboard** → Overall health check
6. **Risk** → Where are the liquidation levels?

---

## IMPORTANT NOTES

### Data Delay:
- Free data sources have 15-30 minute delays
- This is NORMAL for free tiers
- Signals are still actionable for swing trading

### Risk Management:
- This bot is a TOOL, not financial advice
- Always use stop losses
- Never risk more than 1-2% per trade
- The Risk module shows liquidation levels

### Limitations:
- Free hosting may sleep after inactivity (Render keeps it awake)
- 28 pairs monitored (not all 100+ forex pairs)
- 15-minute scan interval (not real-time)

---

## TROUBLESHOOTING

### Bot not responding?
1. Check if deployment is running
2. Verify TELEGRAM_BOT_TOKEN is correct
3. Check logs on your hosting platform

### No signals showing?
1. Market might be ranging (normal)
2. Try `/scan` manually
3. Check `/dashboard` for market state

### Wrong pair data?
- Some exotic pairs may have limited data
- Stick to major pairs (GBPJPY, EURUSD, etc.)

---

## UPGRADING (When Ready)

When you want better performance:
1. **TradingView Premium** ($15/month) → Real-time data + webhooks
2. **Paid VPS** ($5-10/month) → Faster scans, more pairs
3. **Broker API** → Direct execution (advanced)

---

## SUPPORT

If you need help:
1. Check logs in your hosting platform
2. Review the README.md file
3. The bot code is fully commented

**Remember:** Start small, learn the signals, and scale up gradually.

Good luck with your trades! 🎯
