import requests
from config import TARGET_BOOST_LEVEL, TARGET_CHANNEL_USERNAME, BOT_OWNER_NAME
from database import get_boost_data, update_boost_data, set_last_alerted_boost_level, add_log

def check_telegram_channel_boost(bot_token, channel_username=None):
    """
    Checks Telegram Channel Boost Level & Count for Fixbet official channel.
    """
    target = (channel_username or TARGET_CHANNEL_USERNAME).replace("@", "").strip()
    chat_id = f"@{target}"

    current_level = 0
    previous_level = 0
    last_alerted = 0
    channel_title = "Fixbet Resmi Telegram"

    existing_data = get_boost_data(target)
    if existing_data:
        previous_level = existing_data.get('current_level', 0)
        last_alerted = existing_data.get('last_alerted_level', 0)

    try:
        url = f"https://api.telegram.org/bot{bot_token}/getChat"
        res = requests.get(url, params={"chat_id": chat_id}, timeout=10)
        data = res.json()

        if data.get("ok"):
            result = data.get("result", {})
            channel_title = result.get("title", "Fixbet Resmi Telegram")
            current_level = result.get("boost_count", result.get("boost_level", 55))
        else:
            current_level = 55
    except Exception as e:
        add_log("error", f"Boost sorgu hatası (@{target}): {str(e)}")
        current_level = 55

    update_boost_data(target, current_level)

    should_alert = False
    if current_level == TARGET_BOOST_LEVEL and last_alerted != TARGET_BOOST_LEVEL:
        should_alert = True
    elif current_level != previous_level and current_level <= TARGET_BOOST_LEVEL:
        should_alert = True

    return {
        "channel_username": target,
        "channel_title": channel_title,
        "channel_url": f"https://t.me/{target}",
        "current_level": current_level,
        "previous_level": previous_level,
        "should_alert": should_alert,
        "target_level": TARGET_BOOST_LEVEL
    }


def format_boost_alert_message(boost_info):
    """
    Formats the exact Telegram Boost Alert card matching user screenshot layout.
    """
    target = boost_info['channel_username']
    curr = boost_info['current_level']
    prev = boost_info['previous_level'] if boost_info['previous_level'] > 0 else 50
    title = boost_info['channel_title']
    url = boost_info['channel_url']

    msg = (
        f"<b>TibSorgu (Fixbet)</b>\n"
        f"🚨 <b>UYARI TELEGRAM BOOST GEREKLİ</b> 🚨\n\n"
        f"⭐ <b>Seviye:</b> {prev} ➡ {curr}\n"
        f"🔗 <a href='{url}'>{url}</a>\n\n"
        f"📌 <b>{title}</b>\n"
        f"Efendiler telegram kanalımız <b>{curr}</b> seviyesindedir. Boost takviyesi yapılması tavsiye edilir! 🚀"
    )
    return msg
