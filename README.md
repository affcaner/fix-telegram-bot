# 🤖 TibSorgu & Telegram Channel Boost Notification Bot

Ekip Telegram gruplarınızda **TİB / BTK engellerini**, **Güvenli Net filtre durumunu**, **VirusTotal API güvenlik skorlarını** ve **Telegram Kanal Boost Seviyelerini** 7/24 otomatik kontrol edip bildirim gönderen akıllı Telegram botu.

---

## 🌟 Öne Çıkan Özellikler

1. **Gerçek TİB / BTK Engel Kontrolü:**
   - Türkiye ISP DNS (TTNet/Superonline) ve HTTP yönlendirme adresleri (`internet2.btk.gov.tr`) üzerinden alan adının engel durumunu anlık kontrol eder.

2. **Güvenli Net (Güvenli İnternet) Kontrolü:**
   - Aile / Çocuk profili filtrelerinde domainin engel sayfasına düşüp düşmediğini test eder.

3. **VirusTotal API v3 Entegrasyonu:**
   - Domainin VirusTotal üzerinde herhangi bir güvenlik servisi tarafından zararlı veya phishing olarak işaretlenip işaretlenmediğini kontrol eder.

4. **Otomatik Sıralı Domain Mantığı (`fixbet727.com` ➔ `fixbet728.com`):**
   - Aktif domain TİB yediğinde grupta uyarı bildirimi paylaşır ve bir sonraki domaini (`fixbet728.com`) otomatik test edip aktif domain yapar.

5. **Ekip Grubu Akıllı Soru Tespiti:**
   - Grupta biri *"tib yedi domain cano bir sonraki domain temiz midir"* veya *"yeni domain ne"* yazdığında bot anında gerçek kontrol yapıp:
     > *"Efendim, bir sonraki domaininiz fixbet728.com TİB, Güvenli Net ve VirusTotal testlerinden başarıyla geçmiştir, sorunsuz olarak geçiş yapabilirsiniz."* yanıtını verir.

6. **Telegram Kanal Boost Seviye Uyarısı (Seviye 55):**
   - Kanal boost seviyesi 55 olduğunda veya düştüğünde grupta görseldeki şık kart formatında özel uyarı paylaşır:
     ```
     TibSorgu
     🚨 UYARI TELEGRAM BOOST GEREKLİ 🚨

     ⭐ Seviye: 50 ➡️ 49 (Veya Seviye 55)
     🔗 https://t.me/matadorbetresmi
     ```

---

## ⚙️ Kurulum & Yapılandırma

1. `config.py` dosyasını açın:
   - `BOT_TOKEN`: `@BotFather`'dan aldığınız bot token'ı.
   - `VIRUSTOTAL_API_KEY`: VirusTotal'den aldığınız ücretsiz API key (İsteğe bağlı).
   - `TARGET_CHANNEL_USERNAME`: Takip edilecek resmi telegram kanalı kullanıcı adı (ör. `matadorbetresmi` veya `fixbetresmi`).
   - `TARGET_BOOST_LEVEL`: 55

2. Botu başlatın:
   - `START_BOT.bat` dosyasına çift tıklayın veya terminalde `py bot.py` çalıştırın.

3. Botu Ekip Grubuna Ekleme:
   - Botu Telegram grubunuza ekleyin ve gruba `/start` veya `/durum` yazın. Bot grubu otomatik kaydedecektir.

---

## 💬 Bot Komutları

- `/durum`: Aktif domain, yedek domain, TİB/Güvenli Net/VT durumu ve boost puanı.
- `/domain_ekle fixbet727.com`: Sıralı domain dizisini yeniler.
- `/test fixbet728.com`: Anlık TİB + Güvenli Net + VT detaylı sorgulaması.
- `/boost`: Anlık kanal boost durum kartını atar.
