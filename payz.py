import os
import sys
import time
import random
import requests
import re
import asyncio
import logging
import json
from bs4 import BeautifulSoup
from pyrogram import Client

# Disable Pyrogram background spam logs to keep terminal clean
logging.getLogger("pyrogram").setLevel(logging.WARNING)

# --- COLOR DEFINITIONS ---
C_BLUE = "\033[1;34m"
C_GREEN = "\033[1;32m"
C_YELLOW = "\033[1;33m"
C_RED = "\033[1;31m"
C_CYAN = "\033[1;36m"
C_MAGENTA = "\033[1;35m"
C_RESET = "\033[0m"

# --- CONFIGURATION ---
BASE_URL = "https://faucetpayz.com"
TURNSTILE_SITEKEY = "0x4AAAAAAAB-TZt_lwYtViEL"

# File path for credentials storage only (Cookies file removed)
CONFIG_FILE = "config.json"

def load_or_ask_credentials():
    """Loads credentials from file or asks user if not exists."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                data = json.load(f)
                return data.get("username"), data.get("password"), data.get("apikey")
        except Exception:
            pass

    print(f"{C_YELLOW}[!] No saved credentials found. Please login:{C_RESET}")
    username = input("Enter Username: ").strip()
    password = input("Enter Password: ").strip()
    apikey = input("Enter BypassAllShortLinks API Key: ").strip()

    with open(CONFIG_FILE, 'w') as f:
        json.dump({"username": username, "password": password, "apikey": apikey}, f)
    print(f"{C_GREEN}[+] Credentials saved to {CONFIG_FILE}{C_RESET}\n")
    return username, password, apikey

# Get Username and Password dynamically
# Ubah baris ini agar menampung apikey
USERNAME, PASSWORD, APIKEY = load_or_ask_credentials()
# Telegram Client Configuration
API_ID = 28752231
API_HASH = "ec1c1f2c30e2f1855c3edee7e348480b"
BOT_USERNAME = "alpha_solver_bot"
SESSION_NAME = "saved_session"

# Global variable to hold the initialized Pyrogram client
tg_client = None

# Clear screen on start
os.system('clear' if os.name == 'posix' else 'cls')

print(f"{C_MAGENTA}=================================================={C_RESET}")
print(f"{C_CYAN}         FAUCETPAYZ AUTO-SURF BOT v2.6            {C_RESET}")
print(f"{C_CYAN}         TELEGRAM CAPTCHA INTEGRATION MODE        {C_RESET}")
print(f"{C_MAGENTA}=================================================={C_RESET}")

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Linux; Android 10; M2006C3LG Build/QP1A.190711.020) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.7778.178 Mobile Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "en-GB,en;q=0.9,en;q=0.8",
    "x-requested-with": "mark.via.gp"
})

def update_status(msg, color=C_BLUE):
    """Overwrites the current line on the console with a temporary message."""
    sys.stdout.write("\r\033[K" + f"{color}{msg}{C_RESET}")
    sys.stdout.flush()

async def init_telegram_client():
    """Initializes and starts the persistent Pyrogram userbot session."""
    global tg_client
    session_exists = os.path.exists(f"{SESSION_NAME}.session")

    if not session_exists:
        print(f"{C_YELLOW}[!] No existing Telegram session found. Setup required.{C_RESET}")
        phone_number = input("Enter your Telegram Phone Number (with country code, e.g., +9477xxxxxxx): ").strip()
        tg_client = Client(SESSION_NAME, api_id=API_ID, api_hash=API_HASH, phone_number=phone_number)
    else:
        update_status("[*] Connecting saved Telegram session...", C_BLUE)
        tg_client = Client(SESSION_NAME, api_id=API_ID, api_hash=API_HASH)

    await tg_client.start()
    sys.stdout.write("\r\033[K")
    print(f"{C_GREEN}[+] Telegram Session Connected Successfully!{C_RESET}\n")

# Hapus kata 'async' jika ada di depannya
def solve_turnstile_via_api(page_url, sitekey):
    global APIKEY
    if not APIKEY:
        print(f"{C_RED}[- ERROR] API Key tidak ditemukan!{C_RESET}")
        return None
        
    in_url = "https://bypassallshortlinks.space/in.php"
    params_in = {"key": APIKEY, "method": "turnstile", "pageurl": page_url, "sitekey": sitekey, "json": 1}
    
    try:
        response = requests.get(in_url, params=params_in)
        resp_text = response.text.strip()
        
        task_id = None
        if resp_text.startswith("OK|"):
            task_id = resp_text.split("|")[1]
        else:
            json_in = response.json()
            task_id = json_in.get("request")
        
        if not task_id: return None
        print(f"{C_YELLOW}[*] Task submitted (ID: {task_id}). Waiting...{C_RESET}")
        
        # Polling hasil
        res_url = "https://bypassallshortlinks.space/res.php"
        start_time = time.time()
        while (time.time() - start_time) < 60:
            time.sleep(5)
            params_res = {"key": APIKEY, "action": "get", "id": task_id, "json": 1}
            response = requests.get(res_url, params=params_res)
            
            if "OK|" in response.text:
                return response.text.split("|")[1]
            try:
                json_res = response.json()
                if json_res.get("status") == 1: return json_res.get("request")
                if json_res.get("request") == "CAPCHA_NOT_READY": continue
            except: continue
    except Exception as e:
        print(f"{C_RED}[- ERROR] API Solver: {e}{C_RESET}")
    return None

async def login():
    global APIKEY, USERNAME, PASSWORD
    login_url = f"{BASE_URL}/login"
    
    # Set headers
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": BASE_URL
    })

    response = session.get(login_url)
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # 1. Ambil Token CSRF dengan nama yang benar (csrfToken)
    csrf_input = soup.find('input', {'name': 'csrfToken'})
    
    if not csrf_input:
        print(f"{C_RED}[- ERROR] CSRF Token (csrfToken) tidak ditemukan!{C_RESET}")
        return False
        
    token = csrf_input.get('value')
    
    # 2. Ambil sitekey
    sitekey_div = soup.find('div', {'class': 'cf-turnstile'})
    sitekey = sitekey_div.get('data-sitekey') if sitekey_div else TURNSTILE_SITEKEY
    
    print(f"{C_CYAN}[*] Fetching Login Portal...{C_RESET}")
    
    # 3. Selesaikan Captcha
    turnstile_token = solve_turnstile_via_api(login_url, sitekey)
    
    if turnstile_token:
        # 4. Gunakan key 'csrfToken' dan 'username' sesuai hasil debug
        data = {
            "csrfToken": token,
            "username": USERNAME,  # Diubah dari 'email' menjadi 'username'
            "password": PASSWORD,
            "captcha": "turnstile",
            "cf-turnstile-response": turnstile_token,
            "remember": "on" # Biasanya ada field remember
        }
        
        response = session.post(login_url, data=data)
        
        # Cek apakah berhasil login (cek keberadaan Dashboard atau tombol Logout)
        if "Dashboard" in response.text or "Logout" in response.text:
            print(f"{C_GREEN}[+] Login Success!{C_RESET}")
            return True
        else:
            print(f"{C_RED}[- ERROR] Login Failed! Check credentials or 2FA.{C_RESET}")
            return False
    
    return False

def check_balance(initial=False):
    res = session.get(f"{BASE_URL}/account")
    soup = BeautifulSoup(res.text, 'html.parser')
    balance_element = soup.find(id="balance")
    if balance_element:
        bal_str = balance_element.text.strip()
        if initial:
            print(f"{C_CYAN}[BALANCE] Account Wallet State: {bal_str}{C_RESET}")
        else:
            update_status(f"[BALANCE] Updated Balance: {bal_str}\n", C_CYAN)

async def watch_ads():
    """Asynchronously navigates and monitors ad wall tracking."""
    surf_url = f"{BASE_URL}/surf"
    update_status("[*] Loading task directory database...", C_BLUE)
    res = session.get(surf_url)

    sys.stdout.write("\r\033[K")
    soup = BeautifulSoup(res.text, 'html.parser')
    ad_links = soup.find_all('a', class_='ptclinks')
    total_ads = len(ad_links)

    print(f"{C_GREEN}[+] Discovered {total_ads} available ads waiting inside directory.{C_RESET}")
    print(f"{C_MAGENTA}--------------------------------------------------{C_RESET}")

    for idx, ad in enumerate(ad_links, 1):
        ad_route = ad.get('href')
        full_ad_url = f"{BASE_URL}{ad_route}"

        time_element = ad.find('div', class_='pill sec')
        duration = 30
        if time_element:
            duration_text = time_element.text.strip().replace('s', '')
            if duration_text.isdigit():
                duration = int(duration_text)

        slow_wait = random.randint(5, 8)
        for remaining in range(slow_wait, 0, -1):
            update_status(f"[{idx}/{total_ads}] Browsing list directory... Next ad window in {remaining}s", C_BLUE)
            time.sleep(1)

        update_status(f"[{idx}/{total_ads}] Requesting task page layout...", C_BLUE)
        ad_res = session.get(full_ad_url)
        ad_soup = BeautifulSoup(ad_res.text, 'html.parser')

        uid_element = ad_soup.find('input', {'id': 'uid'})
        btn_element = ad_soup.find('button', class_='start-btn')

        if not uid_element or not btn_element:
            continue

        uid = uid_element['value']
        c_val = btn_element['id']

        time.sleep(random.randint(2, 4))
        trigger_url = f"{BASE_URL}/surf"
        params = {'uid': uid, 'c': c_val}
        session.get(trigger_url, params=params)

        total_wait = duration + 6
        for remaining in range(total_wait, 0, -1):
            update_status(f"[{idx}/{total_ads}] Ad Window Active. Streaming frame tracker: {remaining}s left", C_YELLOW)
            time.sleep(1)

        captcha_token = solve_turnstile_via_api(surf_url, TURNSTILE_SITEKEY)
        if not captcha_token:
            print(f"{C_RED}[- FAILED] Verification dropped. Skipping...{C_RESET}")
            continue

        ajax_url = f"{BASE_URL}/ajax/surf"
        ajax_payload = {
            'cf-turnstile-response': captcha_token,
            'uid': uid,
            'c': c_val
        }

        payout_delay = random.randint(2, 4)
        for remaining in range(payout_delay, 0, -1):
            update_status(f"[{idx}/{total_ads}] Captcha cleared! Payout confirmation click in {remaining}s", C_BLUE)
            time.sleep(1)

        session.headers.update({"Referer": full_ad_url, "X-Requested-With": "XMLHttpRequest"})
        ajax_res = session.post(ajax_url, data=ajax_payload)

        try:
            json_res = ajax_res.json()
            sys.stdout.write("\r\033[K")
            if json_res.get("success"):
                print(f"{C_GREEN}[SUCCESS] {json_res.get('message')}{C_RESET}")
            else:
                print(f"{C_RED}[- DENIED] {json_res.get('message')}{C_RESET}")
        except Exception:
            sys.stdout.write("\r\033[K")
            print(f"{C_RED}[- ERROR] Web application firewall rejected submission payload.{C_RESET}")

        session.headers.pop("X-Requested-With", None)
        session.headers.update({"Referer": surf_url})

async def runner():
    """Wrapper function to execute whole orchestration inside a managed loop."""
    await init_telegram_client()
    try:
        if await login():
            check_balance(initial=True)
            time.sleep(3)
            await watch_ads()
            print(f"{C_MAGENTA}--------------------------------------------------{C_RESET}")
            check_balance()
    finally:
        if tg_client:
            update_status("[*] Shutting down Telegram background instance...", C_YELLOW)
            await tg_client.stop()
            sys.stdout.write("\r\033[K")

if __name__ == "__main__":
    asyncio.run(runner())

