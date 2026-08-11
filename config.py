import os

# Telegram Bot Token from @BotFather or Render Environment Variable
BOT_TOKEN = os.environ.get("BOT_TOKEN", "7984512345:AAH_Demo_Telegram_Bot_Token_Replace_Me")

# Target Telegram Channel Username for Boost Checks (without @)
TARGET_CHANNEL_USERNAME = os.environ.get("TARGET_CHANNEL_USERNAME", "fixresmitg")

# Target Channel Boost Level Notification Trigger
TARGET_BOOST_LEVEL = int(os.environ.get("TARGET_BOOST_LEVEL", 55))

# Optional VirusTotal v3 API Key for Domain Reputation Inspection
VIRUSTOTAL_API_KEY = os.environ.get("VIRUSTOTAL_API_KEY", "")

# Domain & Boost Monitoring Interval in Seconds (Default: 30s)
CHECK_INTERVAL_SECONDS = int(os.environ.get("CHECK_INTERVAL_SECONDS", 30))

# SQLite Database Path
DB_PATH = os.environ.get("DB_PATH", "bot_database.db")

# Bot Owner Name for DM Protection
BOT_OWNER_NAME = os.environ.get("BOT_OWNER_NAME", "Canero")

# Default Starting Domain
INITIAL_DOMAIN = os.environ.get("INITIAL_DOMAIN", "fixbet727.com")
