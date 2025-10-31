# Codatta Automation Bot

Bot otomatis untuk melakukan check-in harian di platform Codatta menggunakan multiple wallet addresses.

## ✨ Fitur

- 🔐 Login otomatis menggunakan private key Ethereum
- ✅ Check-in harian otomatis
- 👥 Support multiple accounts (batch processing)
- ⏰ Mode otomatis 24 jam dengan scheduling
- 🔄 Loop harian dengan waktu yang dapat dikonfigurasi
- 🛡️ Menangani duplikat check-in dengan baik

## 📋 Persyaratan

- Python 3.7 atau lebih baru
- pip (Python package manager)

## 🚀 Instalasi

1. Clone repository ini:
```bash
git clone https://github.com/febriyan9346/Codata.git
cd Codata
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Buat file `privatekeys.txt` di folder yang sama dengan `bot.py`:
```bash
touch privatekeys.txt
```

4. Masukkan private key Anda (satu per baris) ke dalam file `privatekeys.txt`:
```
0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef
0xabcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890
```

## ⚙️ Konfigurasi

Buka file `bot.py` dan sesuaikan waktu target untuk mode otomatis:

```python
# Atur jam dan menit target untuk bot berjalan setiap hari
TARGET_HOUR = 7      # Jam (format 24 jam)
TARGET_MINUTE = 0    # Menit
```

## 📖 Cara Penggunaan

Jalankan bot:
```bash
python bot.py
```

### Menu Utama

1. **Login dengan Private Key (Manual)** - Login satu akun untuk testing
2. **Login & Check-in Massal (Sekali Jalan)** - Proses semua akun dari file privatekeys.txt
3. **Lakukan Check-in** - Check-in untuk akun yang sudah login
4. **Jalankan Mode Otomatis 24 Jam** - Bot akan berjalan otomatis setiap hari pada waktu yang ditentukan
5. **Keluar** - Keluar dari program

### Mode Otomatis

Mode otomatis akan:
- Membaca semua private keys dari `privatekeys.txt`
- Melakukan login dan check-in untuk setiap akun
- Menunggu hingga waktu target berikutnya (sesuai TARGET_HOUR dan TARGET_MINUTE)
- Mengulangi proses setiap hari

## ⚠️ Keamanan

- **JANGAN PERNAH** membagikan file `privatekeys.txt` Anda
- **JANGAN** commit file `privatekeys.txt` ke GitHub
- File ini sudah ditambahkan ke `.gitignore` untuk keamanan
- Simpan private key Anda dengan aman

## 🔧 Dependencies

- `requests` - HTTP library
- `curl-cffi` - HTTP client dengan browser impersonation
- `eth-account` - Ethereum account management
- `pytz` - Timezone handling

## 📝 Format File privatekeys.txt

```
# Baris yang dimulai dengan # akan diabaikan
# Anda bisa menambahkan komentar seperti ini

# Akun 1
0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef

# Akun 2
0xabcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890

# Tambahkan lebih banyak private key di bawah ini
```

## 🐛 Troubleshooting

### Error: "File 'privatekeys.txt' tidak ditemukan"
Pastikan file `privatekeys.txt` ada di folder yang sama dengan `bot.py`

### Error: "Tidak ada private key valid"
Pastikan private key Anda:
- Panjangnya 64 karakter (tanpa 0x) atau 66 karakter (dengan 0x)
- Tidak ada spasi atau karakter tambahan

### Error saat instalasi curl-cffi
Jika mengalami masalah instalasi, coba:
```bash
pip install --upgrade pip
pip install curl-cffi --no-cache-dir
```

## 📜 License

MIT License - Lihat file LICENSE untuk detail

## ⚠️ Disclaimer

Bot ini dibuat untuk keperluan edukasi dan automasi personal. Gunakan dengan bijak dan pastikan penggunaan bot tidak melanggar Terms of Service platform Codatta. Pengguna bertanggung jawab penuh atas penggunaan bot ini.

## 🤝 Contributing

Kontribusi selalu diterima! Silakan:
1. Fork repository ini
2. Buat branch baru (`git checkout -b feature/AmazingFeature`)
3. Commit perubahan (`git commit -m 'Add some AmazingFeature'`)
4. Push ke branch (`git push origin feature/AmazingFeature`)
5. Buat Pull Request

## 📧 Support

Jika ada pertanyaan atau masalah, silakan buka issue di GitHub repository ini.

---

Made with ❤️ for Codatta community