"""
Telegram Bot for Forex Alert System
Provides commands for signal retrieval and configuration
"""
import logging
import asyncio
from datetime import datetime
from typing import Dict, List

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

from alert_manager import AlertManager
from config import TELEGRAM_BOT_TOKEN, FOREX_PAIRS, DEFAULT_TIMEFRAME, TIMEFRAMES

logger = logging.getLogger(__name__)

class ForexTelegramBot:
    """Telegram bot interface for forex alerts"""

    def __init__(self):
        self.alert_manager = AlertManager()
        self.application = None
        self.user_settings = {}  # user_id -> settings

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        welcome_message = """
🤖 *Welcome to Forex Alert Bot!*

Your personal 6-module trading assistant is now active.

*Available Commands:*
📊 `/scan` - Scan all pairs for signals
📈 `/signal <PAIR>` - Get detailed analysis for a pair (e.g., /signal GBPJPY)
📉 `/dashboard` - View trend snapshot dashboard
🛡️ `/risk <PAIR>` - View leverage risk zones
⚙️ `/settings` - Configure your preferences
❓ `/help` - Show all commands

*Modules Active:*
✅ Module 1: Support/Resistance Zones
✅ Module 2: Trailing Stop & Bias
✅ Module 3: Fractal Market Structures
✅ Module 4: Volume & Capital Flow
✅ Module 5: Trend Snapshot Dashboard
✅ Module 6: Leverage Risk Zones

The bot scans every 15 minutes automatically.
You'll receive alerts when high-confluence setups form.
        """

        await update.message.reply_text(welcome_message, parse_mode='Markdown')

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_text = """
📚 *Forex Alert Bot - Help Guide*

*Signal Commands:*
`/scan` - Scan all 28 pairs for trading opportunities
`/signal GBPJPY` - Get full 6-module analysis for GBPJPY
`/top` - Show top 5 strongest signals right now

*Analysis Commands:*
`/dashboard` - Trend snapshot across all pairs
`/bias GBPJPY` - Current bias state with volume context
`/structure GBPJPY` - Fractal structure (BoS/CHoCH)
`/volume GBPJPY` - Volume & capital flow analysis
`/risk GBPJPY` - Leverage risk zones

*Settings:*
`/settings` - View current configuration
`/timeframe 1h` - Set default timeframe (15m, 1h, 4h, 1d)
`/pairs` - List all monitored pairs

*Framework Logic:*
A setup needs Structure + Bias + Flow alignment.
Strong signals = 3+ modules confirming same direction.
        """

        await update.message.reply_text(help_text, parse_mode='Markdown')

    async def scan_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /scan command - scan all pairs"""
        await update.message.reply_text("🔍 Scanning all 28 forex pairs... This may take 1-2 minutes.")

        try:
            all_signals = self.alert_manager.scan_all_pairs()

            if not all_signals:
                await update.message.reply_text("⚠️ No signals detected. Market may be ranging.")
                return

            # Get top opportunities
            top_signals = self.alert_manager.get_top_opportunities(all_signals, top_n=5)

            if not top_signals:
                await update.message.reply_text("⚪ No strong signals right now. Waiting for confluence...")
                return

            # Send summary
            summary = "📊 *TOP OPPORTUNITIES*

"
            for i, sig in enumerate(top_signals, 1):
                overall = sig['overall_signal']
                summary += f"*{i}. {sig['symbol']}*
"
                summary += f"Signal: {overall['signal']}
"
                summary += f"Confidence: {overall['confidence']}
"
                summary += f"Price: {sig['price']:.5f}

"

            await update.message.reply_text(summary, parse_mode='Markdown')

            # Send detailed analysis for top signal
            if top_signals:
                await self.send_detailed_signal(update, top_signals[0])

        except Exception as e:
            logger.error(f"Scan error: {str(e)}")
            await update.message.reply_text(f"❌ Error during scan: {str(e)}")

    async def signal_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /signal command - detailed analysis for specific pair"""
        args = context.args

        if not args:
            await update.message.reply_text(
                "❌ Please specify a pair.\nExample: `/signal GBPJPY`",
                parse_mode='Markdown'
            )
            return

        pair = args[0].upper()
        symbol = f"{pair}=X"

        # Check if valid pair
        if symbol not in FOREX_PAIRS:
            # Try to construct symbol
            if len(pair) == 6:
                symbol = f"{pair}=X"
            else:
                await update.message.reply_text(f"❌ Invalid pair: {pair}. Use format like GBPJPY")
                return

        await update.message.reply_text(f"🔍 Analyzing {pair}...")

        try:
            signals = self.alert_manager.scan_pair(symbol)

            if not signals:
                await update.message.reply_text(f"⚠️ Could not fetch data for {pair}")
                return

            await self.send_detailed_signal(update, signals)

        except Exception as e:
            logger.error(f"Signal error for {pair}: {str(e)}")
            await update.message.reply_text(f"❌ Error analyzing {pair}: {str(e)}")

    async def send_detailed_signal(self, update: Update, signals: Dict):
        """Send detailed signal analysis"""
        overall = signals['overall_signal']
        analysis = signals['analysis']

        # Main signal message
        message = f"""
🎯 *SIGNAL: {signals['symbol']}*
⏰ {signals['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}
💰 Price: {signals['price']:.5f}

*📊 OVERALL SIGNAL*
{overall['signal']}
Confidence: {overall['confidence']}
Buy Score: {overall['buy_score']} | Sell Score: {overall['sell_score']}

*📝 REASONS:*
"""
        for reason in overall['reasons']:
            message += f"{reason}\n"

        await update.message.reply_text(message, parse_mode='Markdown')

        # Bias module
        if 'bias' in analysis:
            bias = analysis['bias']
            bias_msg = f"""
🔄 *BIAS STATE*
{bias['bias']}
📊 Volume: {bias['volume_context']}
🛑 Stop Level: {bias['stop_level']:.5f}
"""
            await update.message.reply_text(bias_msg, parse_mode='Markdown')

        # Dashboard
        if 'dashboard' in analysis:
            dashboard_msg = self.alert_manager.dashboard.format_dashboard_message(analysis['dashboard'])
            await update.message.reply_text(dashboard_msg, parse_mode='Markdown')

        # Risk zones
        if 'risk' in analysis:
            risk_msg = self.alert_manager.risk.format_risk_message(analysis['risk'], has_entry=False)
            await update.message.reply_text(risk_msg, parse_mode='Markdown')

        # Active alerts
        if signals['alerts']:
            alerts_msg = "🔔 *ACTIVE ALERTS*

"
            for alert in signals['alerts'][:5]:  # Show max 5
                alerts_msg += f"• {alert.get('message', 'Alert triggered')}\n"
            await update.message.reply_text(alerts_msg, parse_mode='Markdown')

    async def top_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /top command - show top 5 signals"""
        await update.message.reply_text("🔍 Finding top opportunities...")

        try:
            all_signals = self.alert_manager.scan_all_pairs()
            top = self.alert_manager.get_top_opportunities(all_signals, 5)

            if not top:
                await update.message.reply_text("⚪ No strong signals right now.")
                return

            msg = "🏆 *TOP 5 SIGNALS*

"
            for i, sig in enumerate(top, 1):
                overall = sig['overall_signal']
                msg += f"*{i}. {sig['symbol']}* {overall['signal']}\n"
                msg += f"   Confidence: {overall['confidence']} | Price: {sig['price']:.5f}\n\n"

            await update.message.reply_text(msg, parse_mode='Markdown')

        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")

    async def dashboard_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /dashboard command"""
        await update.message.reply_text("📊 Generating dashboard...")

        try:
            all_signals = self.alert_manager.scan_all_pairs()

            msg = "📊 *MARKET DASHBOARD*

"

            for sig in all_signals[:10]:  # Show first 10
                if 'dashboard' in sig['analysis']:
                    dash = sig['analysis']['dashboard']
                    interp = dash.get('combined_interpretation', '')

                    # Add emoji based on interpretation
                    if 'Strong Longs' in interp:
                        emoji = "🟢"
                    elif 'Bearish' in interp:
                        emoji = "🔴"
                    elif 'Divergence' in interp:
                        emoji = "⚠️"
                    else:
                        emoji = "⚪"

                    msg += f"{emoji} *{sig['symbol']}*: {interp}\n"

            await update.message.reply_text(msg, parse_mode='Markdown')

        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")

    async def risk_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /risk command"""
        args = context.args

        if not args:
            await update.message.reply_text("❌ Usage: `/risk GBPJPY`", parse_mode='Markdown')
            return

        pair = args[0].upper()
        symbol = f"{pair}=X" if len(pair) == 6 else pair

        try:
            df = self.alert_manager.data_fetcher.fetch_data(symbol)
            if df is None:
                await update.message.reply_text(f"⚠️ Could not fetch data for {pair}")
                return

            risk_data = self.alert_manager.risk.analyze_risk(df, symbol, entry_price=0)
            risk_msg = self.alert_manager.risk.format_risk_message(risk_data, has_entry=False)

            await update.message.reply_text(risk_msg, parse_mode='Markdown')

        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)}")

    async def settings_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /settings command"""
        user_id = update.effective_user.id

        settings_text = f"""
⚙️ *YOUR SETTINGS*

User ID: `{user_id}`
Default Timeframe: {DEFAULT_TIMEFRAME}
Scan Interval: 15 minutes
Alert Cooldown: 5 minutes

*Active Modules:*
✅ All 6 modules enabled

*Monitored Pairs:* {len(FOREX_PAIRS)} pairs

Use `/timeframe <tf>` to change timeframe
(15m, 1h, 4h, 1d)
        """

        keyboard = [
            [InlineKeyboardButton("15m", callback_data='tf_15m'),
             InlineKeyboardButton("1h", callback_data='tf_1h')],
            [InlineKeyboardButton("4h", callback_data='tf_4h'),
             InlineKeyboardButton("1d", callback_data='tf_1d')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(settings_text, parse_mode='Markdown', reply_markup=reply_markup)

    async def timeframe_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /timeframe command"""
        args = context.args

        if not args:
            await update.message.reply_text("❌ Usage: `/timeframe 1h`", parse_mode='Markdown')
            return

        tf = args[0].lower()
        if tf not in TIMEFRAMES:
            await update.message.reply_text(f"❌ Invalid timeframe. Use: 15m, 1h, 4h, 1d")
            return

        # Store in user settings (would persist to DB in production)
        user_id = update.effective_user.id
        if user_id not in self.user_settings:
            self.user_settings[user_id] = {}
        self.user_settings[user_id]['timeframe'] = tf

        await update.message.reply_text(f"✅ Timeframe set to {tf}")

    async def pairs_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /pairs command"""
        pairs_text = "📋 *MONITORED PAIRS*

"

        for i, pair in enumerate(FOREX_PAIRS, 1):
            clean = pair.replace('=X', '')
            pairs_text += f"{i}. {clean}\n"

        await update.message.reply_text(pairs_text, parse_mode='Markdown')

    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle inline button callbacks"""
        query = update.callback_query
        await query.answer()

        if query.data.startswith('tf_'):
            tf = query.data.replace('tf_', '')
            user_id = update.effective_user.id
            if user_id not in self.user_settings:
                self.user_settings[user_id] = {}
            self.user_settings[user_id]['timeframe'] = tf
            await query.edit_message_text(f"✅ Timeframe set to {tf}")

    async def auto_scan_task(self, context: ContextTypes.DEFAULT_TYPE):
        """Background task for automatic scanning"""
        try:
            all_signals = self.alert_manager.scan_all_pairs()
            top = self.alert_manager.get_top_opportunities(all_signals, 3)

            for sig in top:
                overall = sig['overall_signal']
                if overall['confidence'] in ['High', 'Moderate']:
                    # Send alert to all users (in production, filter by preferences)
                    message = f"""
🚨 *AUTO ALERT: {sig['symbol']}*

{overall['signal']}
Confidence: {overall['confidence']}
Price: {sig['price']:.5f}

*Key Reasons:*
"""
                    for reason in overall['reasons'][:3]:
                        message += f"{reason}\n"

                    # In production, send to subscribed users
                    # For now, just log
                    logger.info(f"Auto alert: {sig['symbol']} - {overall['signal']}")

        except Exception as e:
            logger.error(f"Auto scan error: {str(e)}")

    def run(self):
        """Start the bot"""
        if not TELEGRAM_BOT_TOKEN or TELEGRAM_BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
            logger.error("Telegram bot token not configured!")
            print("❌ ERROR: Please set TELEGRAM_BOT_TOKEN in config.py or .env file")
            return

        self.application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

        # Add handlers
        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("scan", self.scan_command))
        self.application.add_handler(CommandHandler("signal", self.signal_command))
        self.application.add_handler(CommandHandler("top", self.top_command))
        self.application.add_handler(CommandHandler("dashboard", self.dashboard_command))
        self.application.add_handler(CommandHandler("risk", self.risk_command))
        self.application.add_handler(CommandHandler("settings", self.settings_command))
        self.application.add_handler(CommandHandler("timeframe", self.timeframe_command))
        self.application.add_handler(CommandHandler("pairs", self.pairs_command))
        self.application.add_handler(CallbackQueryHandler(self.button_callback))

        # Schedule auto-scan (every 15 minutes)
        # job_queue = self.application.job_queue
        # job_queue.run_repeating(self.auto_scan_task, interval=900, first=10)

        logger.info("Bot started. Press Ctrl+C to stop.")
        print("🤖 Bot is running! Send /start to your bot on Telegram.")

        self.application.run_polling()


if __name__ == "__main__":
    bot = ForexTelegramBot()
    bot.run()
