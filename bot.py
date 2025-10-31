import requests
import json
import time
from datetime import datetime, timedelta
import pytz
# Mengimpor 'Session' dari curl_cffi
from curl_cffi.requests import Session
from eth_account import Account
from eth_account.messages import encode_defunct
# Impor colorama untuk log berwarna
try:
    from colorama import Fore, Style, init
    init(autoreset=True)  # Otomatis reset warna setelah setiap print
except ImportError:
    print("Peringatan: Library 'colorama' tidak ditemukan. Log tidak akan berwarna.")
    print("Silakan instal dengan: pip install colorama")
    # Buat class dummy jika colorama tidak ada
    class DummyColor:
        def __getattr__(self, name):
            return ""
    Fore = DummyColor()
    Style = DummyColor()


# --- KONFIGFIGURASI WAKTU OTOMATIS (WIB/Asia/Jakarta) ---
# Atur jam dan menit target untuk bot berjalan setiap hari.
# Format 24 jam (misal, jam 7 pagi adalah 7, jam 9 malam adalah 21)
TARGET_HOUR = 7
TARGET_MINUTE = 0
# --- AKHIR KONFIGURASI ---


class CodattaBot:
    """
    Bot untuk mengotomatiskan interaksi dengan API Codatta,
    kini menggunakan API curl_cffi yang sudah diperbarui.
    """
    def __init__(self):
        self.base_url = "https://app.codatta.io"
        # Inisialisasi Session dengan parameter 'impersonate' untuk meniru browser
        self.session = Session(impersonate="chrome120")
        self.token = None
        self.user_id = None
        self.current_address = None
        
        self.headers = {
            'accept': 'application/json, text/plain, */*', 'accept-encoding': 'gzip, deflate, br, zstd',
            'accept-language': 'en-US,en;q=0.9', 'cache-control': 'no-cache', 'content-type': 'application/json',
            'origin': 'https://app.codatta.io', 'pragma': 'no-cache', 'referer': 'https://app.codatta.io/app',
            'sec-ch-ua': '"Google Chrome";v="127", "Not?A_Brand";v="8", "Chromium";v="127"', 'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"', 'sec-fetch-dest': 'empty', 'sec-fetch-mode': 'cors', 'sec-fetch-site': 'same-origin',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36'
        }
        self.session.headers.update(self.headers)
        
    def get_nonce(self):
        url = f"{self.base_url}/api/v2/user/nonce"
        payload = {"account_type": "block_chain"}
        try:
            r = self.session.post(url, json=payload, timeout=30)
            r.raise_for_status()
            data = r.json()
            if data.get('success'):
                nonce = data.get('data')
                print(f"{Fore.GREEN}✓ Berhasil mendapatkan nonce.")
                return nonce
            print(f"{Fore.RED}✗ Gagal mendapatkan nonce: {data.get('errorMessage')}")
            return None
        except Exception as e:
            print(f"{Fore.RED}✗ Error request nonce: {e}")
            return None

    def create_siwe_message(self, address, nonce):
        issued_at = datetime.now(pytz.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'
        message = (
            f"app.codatta.io wants you to sign in with your Ethereum account:\n{address}\n\n\n"
            f"URI: https://app.codatta.io/referral/l617742\nVersion: 1\nChain ID: 56\n"
            f"Nonce: {nonce}\nIssued At: {issued_at}"
        )
        return message

    def sign_message(self, message, private_key):
        try:
            if not private_key.startswith('0x'): private_key = '0x' + private_key
            account = Account.from_key(private_key)
            message_encoded = encode_defunct(text=message)
            signed_message = account.sign_message(message_encoded)
            print(f"{Fore.GREEN}✓ Message berhasil ditandatangani.")
            return signed_message.signature.hex()
        except Exception as e:
            print(f"{Fore.RED}✗ Error menandatangani message: {e}")
            return None

    def login(self, private_key):
        try:
            if not private_key.startswith('0x'): private_key = '0x' + private_key
            account = Account.from_key(private_key)
            self.current_address = account.address
            print(f"\n{Style.BRIGHT}{Fore.YELLOW}--- Mencoba login dengan address: {self.current_address} ---{Style.RESET_ALL}")
            
            nonce = self.get_nonce()
            if not nonce: return None
            
            message = self.create_siwe_message(self.current_address, nonce)
            
            signature = self.sign_message(message, private_key)
            if not signature: return None
            
            url = f"{self.base_url}/api/v2/user/login"
            payload = {
                "account_type": "block_chain", "account_enum": "C", "connector": "codatta_wallet",
                "inviter_code": "l617742", "message": message, "nonce": nonce,
                "signature": signature, "address": self.current_address, "chain": "56",
                "source": {"device": "WEB", "channel": "referral-landing", "app": "codatta-platform-website"},
                "wallet_name": "MetaMask"
            }
            
            r = self.session.post(url, json=payload, timeout=30)
            r.raise_for_status()
            data = r.json()
            
            if data.get('success'):
                self.token = data['data'].get('token')
                self.user_id = data['data'].get('user_id')
                self.session.headers.update({'authorization': f"Bearer {self.token}"})
                print(f"{Style.BRIGHT}{Fore.GREEN}✓ LOGIN BERHASIL! User ID: {self.user_id}{Style.RESET_ALL}")
                return data
            else:
                print(f"{Fore.RED}✗ Login gagal: {data.get('errorMessage')}")
                self.token, self.user_id, self.current_address = None, None, None
                return None
        except Exception as e:
            print(f"{Fore.RED}✗ Terjadi error saat login: {e}")
            self.token, self.user_id, self.current_address = None, None, None
            return None

    def is_logged_in(self):
        return self.token is not None

    def check_in(self):
        if not self.is_logged_in():
            print(f"{Fore.RED}✗ Gagal check-in: Anda belum login!")
            return None

        url = f"{self.base_url}/api/v2/check-in/check-in"
        req_headers = self.session.headers.copy()
        req_headers['token'] = self.token

        try:
            r = self.session.post(url, headers=req_headers, json={}, timeout=30)
            r.raise_for_status()
            data = r.json()

            if data.get('success'):
                total = data.get('data', {}).get('total_count', 'N/A')
                print(f"{Style.BRIGHT}{Fore.GREEN}✓ CHECK-IN BERHASIL! Total check-in bulan ini: {total} hari.{Style.RESET_ALL}")
                return data
            else:
                error = data.get('errorMessage', 'Unknown error')
                if "duplicate" in error.lower():
                     print(f"{Fore.CYAN}ℹ️ INFO: Akun ini sudah check-in hari ini.")
                else:
                    print(f"{Fore.RED}✗ Gagal check-in: {error}")
                return {"success": False, "errorMessage": error}
        except Exception as e:
            print(f"{Fore.RED}✗ Error request check-in: {e}")
            return None

def load_private_keys(filename="privatekeys.txt"):
    try:
        with open(filename, 'r') as f:
            keys = [k.strip() for k in f if k.strip() and not k.startswith('#')]
        valid_keys = [k for k in keys if len(k.replace('0x', '')) == 64]
        if not valid_keys:
            print(f"{Fore.YELLOW}✗ Tidak ada private key valid yang ditemukan di '{filename}'.")
        return valid_keys
    except FileNotFoundError:
        print(f"{Style.BRIGHT}{Fore.RED}✗ File '{filename}' tidak ditemukan! Buat file tersebut dan isi dengan private key.{Style.RESET_ALL}")
        return []

def perform_batch_checkin(bot, keys):
    if not keys:
        print(f"{Fore.YELLOW}Tidak ada private key untuk diproses.")
        return

    print(f"\n{Style.BRIGHT}{Fore.CYAN}Memulai proses massal untuk {len(keys)} akun...{Style.RESET_ALL}")
    success_count = 0
    
    for idx, key in enumerate(keys, 1):
        print(f"\n{Style.BRIGHT}{Fore.MAGENTA}{'='*20} Memproses Akun #{idx}/{len(keys)} {'='*20}{Style.RESET_ALL}")
        login_result = bot.login(private_key=key)
        
        if login_result:
            time.sleep(2)
            checkin_result = bot.check_in()
            if checkin_result and (checkin_result.get('success', False) or (checkin_result and "duplicate" in checkin_result.get('errorMessage', '').lower())):
                success_count += 1
        
        if idx < len(keys):
            print(f"{Fore.CYAN}--- Menunggu 5 detik sebelum akun berikutnya... ---")
            time.sleep(5)
            
    print(f"\n{Style.BRIGHT}{Fore.GREEN}{'='*60}{Style.RESET_ALL}")
    print(f"{Style.BRIGHT}{Fore.GREEN}✓ PROSES MASSAL SELESAI!{Style.RESET_ALL}")
    print(f"  {Style.BRIGHT}Total akun berhasil check-in (atau sudah check-in): {Fore.GREEN}{success_count}{Style.RESET_ALL}/{len(keys)}")
    print(f"{Style.BRIGHT}{Fore.GREEN}{'='*60}{Style.RESET_ALL}")

def run_daily_checkin_loop(bot):
    try:
        jakarta_tz = pytz.timezone('Asia/Jakarta')
    except pytz.UnknownTimeZoneError:
        print(f"{Style.BRIGHT}{Fore.RED}✗ Error: Zona waktu 'Asia/Jakarta' tidak ditemukan. Pastikan 'pytz' terinstal.{Style.RESET_ALL}")
        return
        
    print(f"\n{Style.BRIGHT}{Fore.BLUE}[INFO] Mode Otomatis diaktifkan. Target waktu: {TARGET_HOUR:02d}:{TARGET_MINUTE:02d} WIB setiap hari.{Style.RESET_ALL}")
    
    while True:
        keys = load_private_keys()
        if not keys:
            print(f"{Fore.YELLOW}[PERINGATAN] Tidak ada private key di file. Menunggu 60 menit sebelum mencoba lagi...{Style.RESET_ALL}")
            time.sleep(3600)
            continue

        now_wib_start = datetime.now(jakarta_tz)
        print(f"\n{Fore.CYAN}Memulai siklus check-in otomatis pada: {now_wib_start.strftime('%Y-%m-%d %H:%M:%S')} WIB{Style.RESET_ALL}")
        perform_batch_checkin(bot, keys)

        now_wib_end = datetime.now(jakarta_tz)
        target_today = now_wib_end.replace(hour=TARGET_HOUR, minute=TARGET_MINUTE, second=0, microsecond=0)
        
        next_target = target_today + timedelta(days=1) if now_wib_end >= target_today else target_today
        
        sleep_seconds = (next_target - now_wib_end).total_seconds()
        hours, remainder = divmod(sleep_seconds, 3600)
        minutes, _ = divmod(remainder, 60)

        print(f"\n{Style.BRIGHT}{Fore.BLUE}[INFO] Siklus selesai. Bot akan tidur selama {int(hours)} jam {int(minutes)} menit.{Style.RESET_ALL}")
        print(f"{Style.BRIGHT}{Fore.BLUE}[INFO] Akan berjalan kembali pada: {next_target.strftime('%Y-%m-%d %H:%M:%S')} WIB{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}(Tekan Ctrl+C untuk menghentikan bot){Style.RESET_ALL}")
        
        try:
            time.sleep(sleep_seconds)
        except KeyboardInterrupt:
            print(f"\n{Fore.YELLOW}[INFO] Mode otomatis dihentikan oleh pengguna.{Style.RESET_ALL}")
            break

def main():
    # init(autoreset=True) # Pindah ke atas agar import error bisa ditangani
    
    print(f"{Style.BRIGHT}{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    print(f"        {Style.BRIGHT}{Fore.CYAN}CODATTA AUTOMATION BOT (LOGIN & CHECK-IN){Style.RESET_ALL}")
    print(f"{Style.BRIGHT}{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    
    bot = CodattaBot()
    
    while True:
        print(f"\n{Style.BRIGHT}{Fore.MAGENTA}{'='*25} MENU UTAMA {'='*25}{Style.RESET_ALL}")
        print(f"{Style.BRIGHT}1. {Fore.WHITE}Login dengan Private Key (Manual){Style.RESET_ALL}")
        print(f"{Style.BRIGHT}2. {Fore.WHITE}Login & Check-in Massal (Sekali Jalan){Style.RESET_ALL}")
        print(f"{Style.BRIGHT}3. {Fore.WHITE}Lakukan Check-in (Harus login dulu){Style.RESET_ALL}")
        print(f"{Style.BRIGHT}4. {Fore.CYAN}Jalankan Mode Otomatis 24 Jam (Loop){Style.RESET_ALL}")
        print(f"{Style.BRIGHT}5. {Fore.YELLOW}Keluar{Style.RESET_ALL}")
        print(f"{Style.BRIGHT}{Fore.MAGENTA}{'='*60}{Style.RESET_ALL}")
        
        pilihan = input(f"{Style.BRIGHT}Pilih menu (1-5): {Style.RESET_ALL}").strip()
        
        if pilihan == "1":
            pk = input(f"{Fore.YELLOW}Masukkan Private Key: {Style.RESET_ALL}").strip()
            if len(pk.replace('0x', '')) == 64: bot.login(pk)
            else: print(f"{Fore.RED}✗ Private key tidak valid!")
        elif pilihan == "2":
            keys = load_private_keys()
            perform_batch_checkin(bot, keys)
        elif pilihan == "3":
            bot.check_in()
        elif pilihan == "4":
            run_daily_checkin_loop(bot)
            break
        elif pilihan == "5":
            print(f"\n{Style.BRIGHT}{Fore.GREEN}Terima kasih! Sampai jumpa! 👋\n{Style.RESET_ALL}")
            break
        else:
            print(f"{Fore.RED}✗ Pilihan tidak valid.")
        
        if pilihan != '4':
            input(f"\n{Fore.YELLOW}Tekan Enter untuk kembali ke menu...{Style.RESET_ALL}")

if __name__ == "__main__":
    main()
