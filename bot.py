import logging
import asyncio
import os
import sys
import re
import time
import threading
import requests
from datetime import datetime
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

import config
import database as db
from domain_checker import check_full_domain, check_tib_status
from boost_checker import check_telegram_channel_boost, format_boost_alert_message

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ==============================================================================
# RENDER.COM HEALTH CHECK HTTP SERVER & KEEP-ALIVE PING
# ==============================================================================
flask_app = Flask(__name__)

@flask_app.route('/')
@flask_app.route('/health')
def health_check():
    active = db.get_active_domain()
    active_name = active['full_domain'] if active else "fixbet727.com"
    return {
        "status": "online",
        "bot": "Fixbet TibSorgu & Boost Bot",
        "owner": config.BOT_OWNER_NAME,
        "active_domain": active_name,
        "target_channel": config.TARGET_CHANNEL_USERNAME,
        "target_boost_level": config.TARGET_BOOST_LEVEL
    }, 200

def run_flask_health_server():
    port = int(os.environ.get("PORT", 10000))
    flask_app.run(host="0.0.0.0", port=port)

def run_keep_alive():
    """
    Pings the Render.com health endpoint every 4 minutes to prevent free instance sleep/spin down.
    """
    external_url = os.environ.get("RENDER_EXTERNAL_URL", "https://fix-telegram-bot.onrender.com")
    if not external_url.endswith("/health"):
        health_url = f"{external_url.rstrip('/')}/health"
    else:
        health_url = external_url

    print(f"🔄 Keep-Alive Otomatik Uyanık Tutma Servisi Aktif: {health_url}")
    time.sleep(15)

    while True:
        try:
            resp = requests.get(health_url, timeout=10)
            logger.info(f"⏰ Keep-alive ping sent to {health_url} - Status: {resp.status_code}")
        except Exception as err:
            logger.warning(f"⚠️ Keep-alive ping error: {err}")
        time.sleep(240)  # Ping every 4 minutes (240s)

# ==============================================================================
# COMMAND HANDLERS
# ==============================================================================
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    if chat.type in ['group', 'supergroup']:
        db.register_group(chat.id, chat.title)
        await update.message.reply_text(
            f"🤖 <b>Fixbet TibSorgu & Boost Bildirici Bot Aktif!</b>\n"
            f"Grubunuz (<b>{chat.title}</b>) otomatik kayıt edildi.\n\n"
            f"TİB engelleri, Güvenli Net filtreleri ve VirusTotal kontrolleri 7/24 yapılacaktır.",
            parse_mode='HTML'
        )
    else:
        await update.message.reply_text(
            f"👑 <b>Benim tek bir sahibim var, o da {config.BOT_OWNER_NAME}!</b>\n\n"
            f"O olmadan sizlere özelden bireysel cevap veremem efendim! 😊\n\n"
            f"Fixbet ekibimizin Telegram grubunda TİB, Güvenli Net ve Boost durumlarını otomatik takip etmekle görevliyim. "
            f"Sorularınız için Canero beyi veya ekip grubumuzu bekleyiniz! ✨",
            parse_mode='HTML'
        )

async def durum_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    active_dom = db.get_active_domain()
    next_dom = db.get_next_domain()
    boost_info = check_telegram_channel_boost(context.bot.token)

    active_str = active_dom['full_domain'] if active_dom else "fixbet727.com"
    next_str = next_dom['full_domain'] if next_dom else "fixbet728.com"

    tib_txt = '❌ TİB Yedi!' if active_dom and active_dom.get('is_tib') else '✅ Temiz (Aktif)'
    safenet_txt = '✅ Temiz' if active_dom and active_dom.get('is_safenet_clean') else '⚠️ Engelli'
    vt_txt = '✅ Clean (0/90)' if active_dom and active_dom.get('is_virustotal_clean') else '⚠️ Uyarı'

    curr_lvl = boost_info['current_level']
    target_lvl = config.TARGET_BOOST_LEVEL
    ch_url = boost_info['channel_url']

    msg = (
        f"🛡️ <b>FIXBET SİSTEM ANLIK DURUM RAPORU</b>\n\n"
        f"🌐 <b>Aktif Domain:</b> <code>{active_str}</code>\n"
        f"  ├ TİB Durumu: {tib_txt}\n"
        f"  ├ Güvenli Net: {safenet_txt}\n"
        f"  └ VirusTotal: {vt_txt}\n\n"
        f"⏭️ <b>Bir Sonraki Yedek Domain:</b> <code>{next_str}</code>\n\n"
        f"⭐ <b>Fixbet Telegram Kanal Boost:</b> Seviye {curr_lvl} (Hedef: {target_lvl})\n"
        f"🔗 <a href='{ch_url}'>{ch_url}</a>"
    )

    await update.message.reply_text(msg, parse_mode='HTML', disable_web_page_preview=True)

async def domain_ekle_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        return await update.message.reply_text("Lütfen bir domain girin. Örnek: <code>/domain_ekle fixbet727.com</code>", parse_mode='HTML')
    
    domain_input = context.args[0]
    db.add_custom_domain(domain_input)
    
    active = db.get_active_domain()
    nxt = db.get_next_domain()

    act_name = active['full_domain'] if active else domain_input
    nxt_name = nxt['full_domain'] if nxt else 'Yok'

    await update.message.reply_text(
        f"✅ <b>Fixbet Domain Dizisi Başarıyla Güncellendi!</b>\n\n"
        f"📍 <b>Aktif Domain:</b> <code>{act_name}</code>\n"
        f"⏭️ <b>Sıradaki Domain:</b> <code>{nxt_name}</code>",
        parse_mode='HTML'
    )

async def test_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    target_domain = context.args[0] if context.args else (db.get_active_domain() or {}).get('full_domain', 'fixbet727.com')
    
    msg_wait = await update.message.reply_text(f"🔍 <b>{target_domain}</b> için TİB + Güvenli Net + VirusTotal kontrolü yapılıyor...", parse_mode='HTML')
    
    result = check_full_domain(target_domain)
    
    tib_status = '❌ TİB YEDİ!' if result['is_tib'] else '✅ TEMİZ (Engel Yok)'
    safenet_status = '✅ TEMİZ (Aile/Çocuk Filtresi Temiz)' if result['is_safenet_clean'] else '⚠️ ENGEL TESPİT EDİLDİ'
    vt_count = result['virustotal_count']
    vt_status = '✅ TEMİZ (0 Zararlı Tespit)' if result['is_virustotal_clean'] else f'⚠️ {vt_count} Servis Zararlı İşaretledi'
    eval_status = '🟢 Sorunsuz Geçiş Yapılabilir' if result['is_fully_clean'] else '🔴 Kullanıma Uygun Değil'

    report = (
        f"📋 <b>Sorgu Sonucu:</b> <code>{target_domain}</code>\n\n"
        f"• <b>TİB / BTK Engeli:</b> {tib_status}\n"
        f"• <b>Güvenli Net Filtre:</b> {safenet_status}\n"
        f"• <b>VirusTotal API Skor:</b> {vt_status}\n\n"
        f"<b>Genel Değerlendirme:</b> {eval_status}"
    )

    await msg_wait.edit_text(report, parse_mode='HTML')

async def boost_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    boost_info = check_telegram_channel_boost(context.bot.token)
    msg = format_boost_alert_message(boost_info)
    
    reply_markup = InlineKeyboardMarkup([[
        InlineKeyboardButton("📢 KANALI GÖRÜNTÜLE", url=boost_info['channel_url'])
    ]])

    await update.message.reply_text(msg, parse_mode='HTML', reply_markup=reply_markup)


# ==============================================================================
# PRIVATE MESSAGE (DM) PROTECTION: "SAHİBİM CANERO"
# ==============================================================================
async def handle_private_dm_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    if chat.type == 'private':
        owner_name = config.BOT_OWNER_NAME
        dm_reply = (
            f"👑 <b>Benim tek bir sahibim var, o da {owner_name}!</b>\n\n"
            f"O olmadan sizlere özelden bireysel cevap veremem efendim! 😊\n\n"
            f"Fixbet ekibimizin Telegram grubunda TİB, Güvenli Net ve Boost durumlarını otomatik takip etmekle görevliyim. "
            f"Sorularınız için Canero beyi veya ekip grubumuzu bekleyiniz! ✨"
        )
        await update.message.reply_text(dm_reply, parse_mode='HTML')


# ==============================================================================
# SMART GROUP KEYWORD QUESTION HANDLER
# ==============================================================================
async def handle_group_keyword_questions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    chat = update.effective_chat
    if chat.type == 'private':
        return await handle_private_dm_messages(update, context)

    text = update.message.text.lower()
    db.register_group(chat.id, chat.title)

    keywords = ["tib yedi", "tıp yedi", "sonraki domain", "yeni domain", "temiz mi", "gecis yap", "domain ne", "cano"]
    
    if any(kw in text for kw in keywords):
        active_dom = db.get_active_domain()
        next_dom = db.get_next_domain()

        if not next_dom and active_dom:
            match = re.match(r'([a-zA-Z]+)(\d+)\.com', active_dom['full_domain'])
            if match:
                prefix = match.group(1)
                next_num = int(match.group(2)) + 1
                next_domain_name = f"{prefix}{next_num}.com"
            else:
                next_domain_name = active_dom['full_domain']
        elif next_dom:
            next_domain_name = next_dom['full_domain']
        else:
            next_domain_name = "fixbet728.com"

        check_res = check_full_domain(next_domain_name)

        tib_res = "❌ Engelli" if check_res['is_tib'] else "✅ Temiz"
        safenet_res = "✅ Temiz" if check_res['is_safenet_clean'] else "⚠️ Engelli"
        vt_res = "✅ Temiz" if check_res['is_virustotal_clean'] else "⚠️ Uyarı"

        if check_res['is_fully_clean']:
            reply_msg = (
                f"Efendim, bir sonraki domaininiz <b>{next_domain_name}</b> "
                f"TİB, Güvenli Net ve VirusTotal testlerinden başarıyla geçmiştir. "
                f"Sorunsuz olarak geçiş yapabilirsiniz. 🟢"
            )
        else:
            reply_msg = (
                f"⚠️ Efendim, bir sonraki domain <b>{next_domain_name}</b> incelendi:\n"
                f"TİB: {tib_res} | Güvenli Net: {safenet_res} | VirusTotal: {vt_res}"
            )

        await update.message.reply_text(reply_msg, parse_mode='HTML', reply_to_message_id=update.message.message_id)


# ==============================================================================
# PERIODIC BACKGROUND JOB (TİB CHECK & BOOST MONITOR)
# ==============================================================================
async def job_check_domains_and_boost(context: ContextTypes.DEFAULT_TYPE):
    groups = db.get_registered_groups()
    if not groups:
        return

    active_dom = db.get_active_domain()
    if active_dom:
        current_domain = active_dom['full_domain']
        is_blocked = check_tib_status(current_domain)

        if is_blocked and not active_dom.get('is_tib'):
            db.update_domain_status(current_domain, is_tib=True, is_safenet_clean=False, is_virustotal_clean=True)
            db.add_log("warning", f"🚨 FIXBET TİB ENGELİ TESPİT EDİLDİ: {current_domain}")

            next_dom = db.get_next_domain()
            next_domain_name = next_dom['full_domain'] if next_dom else "fixbet728.com"
            next_check = check_full_domain(next_domain_name)

            db.set_active_domain(next_domain_name)

            t_status = '✅ Temiz' if not next_check['is_tib'] else '❌ Engelli'
            s_status = '✅ Temiz' if next_check['is_safenet_clean'] else '⚠️ Engelli'
            v_status = '✅ Clean (0/90)' if next_check['is_virustotal_clean'] else '⚠️ Uyarı'

            alert_msg = (
                f"🚨 <b>FIXBET UYARI: DOMAIN TİB YEDİ!</b> 🚨\n\n"
                f"❌ <b>Erişimi Engellenen Domain:</b> <code>{current_domain}</code>\n\n"
                f"✅ <b>Kontrol Edilen Yeni Domain:</b> <code>{next_domain_name}</code>\n"
                f"├ TİB Durumu: {t_status}\n"
                f"├ Güvenli Net: {s_status}\n"
                f"└ VirusTotal: {v_status}\n\n"
                f"<b>Efendim, yeni domain {next_domain_name} temizdir, sorunsuz geçiş yapabilirsiniz.</b>"
            )

            for g in groups:
                try:
                    await context.bot.send_message(chat_id=g['group_id'], text=alert_msg, parse_mode='HTML')
                except Exception as e:
                    logger.error(f"Group broadcast error ({g['group_id']}): {e}")

    try:
        boost_info = check_telegram_channel_boost(context.bot.token)
        if boost_info.get('should_alert'):
            boost_msg = format_boost_alert_message(boost_info)
            reply_markup = InlineKeyboardMarkup([[
                InlineKeyboardButton("📢 KANALI GÖRÜNTÜLE", url=boost_info['channel_url'])
            ]])
            
            db.set_last_alerted_boost_level(boost_info['channel_username'], boost_info['current_level'])

            for g in groups:
                try:
                    await context.bot.send_message(
                        chat_id=g['group_id'],
                        text=boost_msg,
                        parse_mode='HTML',
                        reply_markup=reply_markup
                    )
                except Exception as e:
                    logger.error(f"Boost alert error ({g['group_id']}): {e}")
    except Exception as boost_err:
        logger.error(f"Boost job error: {boost_err}")


# ==============================================================================
# MAIN BOT RUNNER
# ==============================================================================
def main():
    token = os.environ.get("BOT_TOKEN", config.BOT_TOKEN)

    # 1. Start Flask Health HTTP Server Thread
    server_thread = threading.Thread(target=run_flask_health_server, daemon=True)
    server_thread.start()

    # 2. Start Keep-Alive Ping Thread (Prevents Render Free Tier Sleep)
    ping_thread = threading.Thread(target=run_keep_alive, daemon=True)
    ping_thread.start()

    if not token or "Replace_Me" in token:
        print("===================================================================")
        print("⚠️ UYARI: BOT_TOKEN Environment Variable tanımlanmadı!")
        print("Render -> Environment Variables alanından BOT_TOKEN ekleyin.")
        print("===================================================================")
        server_thread.join()
        return

    try:
        application = Application.builder().token(token).build()

        application.add_handler(CommandHandler("start", start_command))
        application.add_handler(CommandHandler("help", start_command))
        application.add_handler(CommandHandler("durum", durum_command))
        application.add_handler(CommandHandler("domain_ekle", domain_ekle_command))
        application.add_handler(CommandHandler("test", test_command))
        application.add_handler(CommandHandler("boost", boost_command))

        application.add_handler(MessageHandler(filters.ChatType.PRIVATE & ~filters.COMMAND, handle_private_dm_messages))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_group_keyword_questions))

        job_queue = application.job_queue
        if job_queue:
            job_queue.run_repeating(job_check_domains_and_boost, interval=config.CHECK_INTERVAL_SECONDS, first=10)

        print("===============================================================")
        print(f"🚀 Fixbet TibSorgu & Boost Bot Çalışıyor... (Sahibi: {config.BOT_OWNER_NAME})")
        print(f"🌐 Render.com Health Endpoint Active on Port {os.environ.get('PORT', 10000)}")
        print("🔄 Render Auto Keep-Alive 24/7 Engine Enabled!")
        print("===============================================================")

        application.run_polling()

    except Exception as err:
        logger.error(f"Bot başlama hatası: {err}")
        print(f"❌ Bot Başlatma Hatası: {err}")
        server_thread.join()

if __name__ == "__main__":
    main()
