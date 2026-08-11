import os

# Telegram Bot Token (Obtained from @BotFather)
BOT_TOKEN = os.environ.get("BOT_TOKEN", "7984512345:AAH_Demo_Telegram_Bot_Token_Replace_Me")

# VirusTotal API Key (Free API key from virustotal.com)
VIRUSTOTAL_API_KEY = os.environ.get("VIRUSTOTAL_API_KEY", "")

# Target Telegram Channel for Fixbet Boost Tracking
TARGET_CHANNEL_USERNAME = os.environ.get("TARGET_CHANNEL_USERNAME", "fixbetresmi")

# Bot Owner Name
BOT_OWNER_NAME = "Canero"

# Target Boost Level Alert Threshold (Triggers alert when level hits or drops to 55)
TARGET_BOOST_LEVEL = 55

# Background Check Interval (in seconds)
CHECK_INTERVAL_SECONDS = 30
