import requests
import json
import time
from datetime import datetime, timedelta
import pytz
# Mengimpor 'Session' dari curl_cffi
from curl_cffi.requests import Session
from eth_account import Account
from eth_account.messages import encode_defunct

# --- KONFIGURASI WAKTU OTOMATIS (WIB/Asia/Jakarta) ---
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
                print(f"✓ Berhasil mendapatkan nonce.")
                return nonce
            print(f"✗ Gagal mendapatkan nonce: {data.get('errorMessage')}")
            return None
        except Exception as e:
            print(f"✗ Error request nonce: {e}")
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
            print(f"✓ Message berhasil ditandatangani.")
            return signed_message.signature.hex()
        except Exception as e:
            print(f"✗ Error menandatangani message: {e}")
            return None

    def login(self, private_key):
        try:
            if not private_key.startswith('0x'): private_key = '0x' + private_key
            account = Account.from_key(private_key)
            self.current_address = account.address
            print(f"\n--- Mencoba login dengan address: {self.current_address} ---")
            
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
                print(f"✓ LOGIN BERHASIL! User ID: {self.user_id}")
                return data
            else:
                print(f"✗ Login gagal: {data.get('errorMessage')}")
                self.token, self.user_id, self.current_address = None, None, None
                return None
        except Exception as e:
            print(f"✗ Terjadi error saat login: {e}")
            self.token, self.user_id, self.current_address = None, None, None
            return None

    def is_logged_in(self):
        return self.token is not None

    def check_in(self):
        if not self.is_logged_in():
            print("✗ Gagal check-in: Anda belum login!")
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
                print(f"✓ CHECK-IN BERHASIL! Total check-in bulan ini: {total} hari.")
                return data
            else:
                error = data.get('errorMessage', 'Unknown error')
                if "duplicate" in error.lower():
                     print(f"ℹ️ INFO: Akun ini sudah check-in hari ini.")
                else:
                    print(f"✗ Gagal check-in: {error}")
                return {"success": False, "errorMessage": error}
        except Exception as e:
            print(f"✗ Error request check-in: {e}")
            return None

def load_private_keys(filename="privatekeys.txt"):
    try:
        with open(filename, 'r') as f:
            keys = [k.strip() for k in f if k.strip() and not k.startswith('#')]
        valid_keys = [k for k in keys if len(k.replace('0x', '')) == 64]
        if not valid_keys:
            print(f"✗ Tidak ada private key valid yang ditemukan di '{filename}'.")
        return valid_keys
    except FileNotFoundError:
        print(f"✗ File '{filename}' tidak ditemukan! Buat file tersebut dan isi dengan private key.")
        return []

def perform_batch_checkin(bot, keys):
    if not keys:
        print("Tidak ada private key untuk diproses.")
        return

    print(f"\nMemulai proses massal untuk {len(keys)} akun...")
    success_count = 0
    
    for idx, key in enumerate(keys, 1):
        print(f"\n{'='*20} Memproses Akun #{idx}/{len(keys)} {'='*20}")
        login_result = bot.login(private_key=key)
        
        if login_result:
            time.sleep(2)
            checkin_result = bot.check_in()
            if checkin_result and (checkin_result.get('success', False) or (checkin_result and "duplicate" in checkin_result.get('errorMessage', '').lower())):
                success_count += 1
        
        if idx < len(keys):
            time.sleep(5)
            
    print(f"\n{'='*60}")
    print("✓ PROSES MASSAL SELESAI!")
    print(f"  Total akun berhasil check-in (atau sudah check-in): {success_count}/{len(keys)}")
    print(f"{'='*60}")

def run_daily_checkin_loop(bot):
    try:
        jakarta_tz = pytz.timezone('Asia/Jakarta')
    except pytz.UnknownTimeZoneError:
        print("✗ Error: Zona waktu 'Asia/Jakarta' tidak ditemukan. Pastikan 'pytz' terinstal.")
        return
        
    print(f"\n[INFO] Mode Otomatis diaktifkan. Target waktu: {TARGET_HOUR:02d}:{TARGET_MINUTE:02d} WIB setiap hari.")
    
    while True:
        keys = load_private_keys()
        if not keys:
            print("[PERINGATAN] Tidak ada private key di file. Menunggu 60 menit sebelum mencoba lagi...")
            time.sleep(3600)
            continue

        now_wib_start = datetime.now(jakarta_tz)
        print(f"\nMemulai siklus check-in otomatis pada: {now_wib_start.strftime('%Y-%m-%d %H:%M:%S')} WIB")
        perform_batch_checkin(bot, keys)

        now_wib_end = datetime.now(jakarta_tz)
        target_today = now_wib_end.replace(hour=TARGET_HOUR, minute=TARGET_MINUTE, second=0, microsecond=0)
        
        next_target = target_today + timedelta(days=1) if now_wib_end >= target_today else target_today
        
        sleep_seconds = (next_target - now_wib_end).total_seconds()
        hours, remainder = divmod(sleep_seconds, 3600)
        minutes, _ = divmod(remainder, 60)

        print(f"\n[INFO] Siklus selesai. Bot akan tidur selama {int(hours)} jam {int(minutes)} menit.")
        print(f"[INFO] Akan berjalan kembali pada: {next_target.strftime('%Y-%m-%d %H:%M:%S')} WIB")
        print("(Tekan Ctrl+C untuk menghentikan bot)")
        
        try:
            time.sleep(sleep_seconds)
        except KeyboardInterrupt:
            print("\n[INFO] Mode otomatis dihentikan oleh pengguna.")
            break

def main():
    bot = CodattaBot()
    print("="*60)
    print("        CODATTA AUTOMATION BOT (LOGIN & CHECK-IN)")
    print("="*60)
    
    while True:
        print("\n" + "="*25 + " MENU UTAMA " + "="*25)
        print("1. Login dengan Private Key (Manual)")
        print("2. Login & Check-in Massal (Sekali Jalan)")
        print("3. Lakukan Check-in (Harus login dulu)")
        print("4. Jalankan Mode Otomatis 24 Jam (Loop)")
        print("5. Keluar")
        print("="*60)
        
        pilihan = input("Pilih menu (1-5): ").strip()
        
        if pilihan == "1":
            pk = input("Masukkan Private Key: ").strip()
            if len(pk.replace('0x', '')) == 64: bot.login(pk)
            else: print("✗ Private key tidak valid!")
        elif pilihan == "2":
            keys = load_private_keys()
            perform_batch_checkin(bot, keys)
        elif pilihan == "3":
            bot.check_in()
        elif pilihan == "4":
            run_daily_checkin_loop(bot)
            break
        elif pilihan == "5":
            print("\nTerima kasih! Sampai jumpa! 👋\n")
            break
        else:
            print("✗ Pilihan tidak valid.")
        
        if pilihan != '4':
            input("\nTekan Enter untuk kembali ke menu...")

if __name__ == "__main__":
    main()
