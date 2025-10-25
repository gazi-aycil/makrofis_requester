#!/usr/bin/env python3
"""
14 dakikada bir belirtilen URL'ye GET isteği atan script.
23:59 - 08:00 arasında (Türkiye saatiyle) çalışmaz.
"""

import time
import logging
import requests
from requests.exceptions import RequestException
from datetime import datetime
import pytz   # pip install pytz

### --- CONFIG --- ###
URL = "https://makrofis-katalog-vjsa.onrender.com/api/health"
METHOD = "GET"
HEADERS = {"User-Agent": "keepalive-bot/1.0 (+you@example.com)"}
POST_DATA = None
INTERVAL_SECONDS = 14 * 60
TIMEOUT = 70
MAX_RETRIES = 3
BACKOFF_FACTOR = 2
LOG_FILE = "/var/log/requester.log"
ENABLE_LOG_FILE = False
### --- /CONFIG --- ###

# setup logging
logger = logging.getLogger("requester")
logger.setLevel(logging.INFO)
fmt = logging.Formatter("%(asctime)s %(levelname)s: %(message)s")
sh = logging.StreamHandler()
sh.setFormatter(fmt)
logger.addHandler(sh)
if ENABLE_LOG_FILE:
    fh = logging.FileHandler(LOG_FILE)
    fh.setFormatter(fmt)
    logger.addHandler(fh)

# Türkiye saat dilimi
TZ_TURKEY = pytz.timezone("Europe/Istanbul")

def is_sleep_time():
    """23:59 - 08:00 arası mı kontrol eder"""
    now_tr = datetime.now(TZ_TURKEY)
    current_time = now_tr.time()
    # 23:59'dan sonra veya 08:00'den önceyse
    return (current_time >= datetime.strptime("23:59", "%H:%M").time() or
            current_time < datetime.strptime("08:00", "%H:%M").time())

def do_request():
    session = requests.Session()
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            ts = datetime.utcnow().isoformat() + "Z"
            logger.info(f"Attempt {attempt}: {METHOD} {URL} (timestamp={ts})")
            if METHOD.upper() == "GET":
                r = session.get(URL, headers=HEADERS, timeout=TIMEOUT)
            else:
                r = session.post(URL, headers=HEADERS, data=POST_DATA, timeout=TIMEOUT)
            logger.info(f"Response: {r.status_code} - {len(r.content)} bytes")
            if r.status_code >= 500:
                raise RequestException(f"Server error {r.status_code}")
            return True
        except RequestException as e:
            logger.warning(f"Request failed (attempt {attempt}): {e}")
            if attempt < MAX_RETRIES:
                wait = BACKOFF_FACTOR ** (attempt - 1)
                logger.info(f"Bekleniyor {wait}s ve yeniden deneniyor...")
                time.sleep(wait)
            else:
                logger.error("Maksimum deneme sayısına ulaşıldı, atlanıyor.")
                return False

def main_loop():
    logger.info("Başlıyor. CTRL+C ile durdurulabilir.")
    try:
        while True:
            # --- çalışma saati kontrolü ---
            if is_sleep_time():
                now_tr = datetime.now(TZ_TURKEY).strftime("%H:%M")
                logger.info(f"Saat {now_tr} — uyku aralığı (23:59-08:00). 10 dk bekleniyor...")
                time.sleep(10 * 60)
                continue
            # --- /çalışma saati kontrolü ---

            start = time.time()
            do_request()
            elapsed = time.time() - start
            sleep_for = INTERVAL_SECONDS - elapsed
            if sleep_for <= 0:
                logger.warning("İstekler beklenenden uzun sürdü; hemen yenileniyor.")
                continue
            else:
                mins = int(sleep_for // 60)
                secs = int(sleep_for % 60)
                logger.info(f"{mins} dakika {secs} saniye bekleniyor...")
                time.sleep(sleep_for)
    except KeyboardInterrupt:
        logger.info("Kullanıcı tarafından durduruldu. Çıkılıyor.")

if __name__ == "__main__":
    main_loop()
