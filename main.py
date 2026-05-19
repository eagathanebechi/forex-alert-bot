"""
Forex Alert Bot - Main Entry Point
"""
import logging
import sys
from telegram_bot import ForexTelegramBot

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('forex_bot.log')
    ]
)

logger = logging.getLogger(__name__)

def main():
    """Main entry point"""
    logger.info("Starting Forex Alert Bot...")

    bot = ForexTelegramBot()
    bot.run()

if __name__ == "__main__":
    main()
