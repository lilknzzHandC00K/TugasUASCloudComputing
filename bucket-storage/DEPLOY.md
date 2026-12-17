# Panduan Deploy Bucket Storage ke Cloud Server

Aplikasi menyimpan file di **disk server** (`DATA_DIR`), sehingga butuh server dengan
penyimpanan persisten. Cocok untuk VPS/VM: Sumopod, Google Compute Engine, Alibaba ECS,
Azure VM, atau AWS EC2. Platform serverless seperti Vercel/Cloudflare Workers memiliki
disk sementara, jadi data yang diunggah akan hilang; jangan dipakai untuk aplikasi ini.

## Opsi A - VM Ubuntu 22.04/24.04 + systemd + Nginx

```bash
# 1. Pasang Node.js 22 dan Nginx
sudo apt update && sudo apt install -y nginx curl unzip
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
sudo apt install -y nodejs

# 2. Unggah project (dari komputer lokal) lalu ekstrak ke direktori web server
scp bucket-storage.zip user@IP_SERVER:/tmp/
sudo mkdir -p /var/www/bucket-storage
sudo unzip /tmp/bucket-storage.zip -d /var/www/ && cd /var/www/bucket-storage

# 3. Pasang dependensi dan beri hak akses
sudo npm ci --omit=dev
sudo mkdir -p data && sudo chown -R www-data:www-data /var/www/bucket-storage

# 4. Jalankan sebagai service
sudo cp deploy/bucket-storage.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now bucket-storage
curl http://127.0.0.1:3000/healthz      # harus: {"status":"ok"}

# 5. Konfigurasi Nginx (reverse proxy port 80 -> 3000)
sudo cp deploy/nginx.conf /etc/nginx/sites-available/bucket-storage
sudo ln -sf /etc/nginx/sites-available/bucket-storage /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx

# 6. Buka port 80/443 di firewall / security group penyedia cloud, lalu isi data awal
node tools/seed.js http://127.0.0.1:3000
```

Akses publik: `http://IP_SERVER/` (atau domain Anda). HTTPS opsional:
`sudo apt install -y certbot python3-certbot-nginx && sudo certbot --nginx`.

## Opsi B - Docker

```bash
docker build -t bucket-storage .
docker run -d --name bucket-storage --restart=always -p 80:3000 -v bucket-data:/data bucket-storage
docker exec bucket-storage node tools/seed.js http://127.0.0.1:3000
```

## Variabel lingkungan

| Variabel | Default | Keterangan |
|---|---|---|
| `PORT` | `3000` | Port aplikasi |
| `DATA_DIR` | `./data` | Lokasi penyimpanan bucket |
| `MAX_FILE_MB` | `25` | Batas ukuran per file |

## Verifikasi setelah deploy

```bash
python3 tools/e2e_test.py http://IP_SERVER ./docs/screenshots_deploy
```

Perintah ini menjalankan seluruh pengujian di server publik dan menyimpan screenshot sebagai bukti.
