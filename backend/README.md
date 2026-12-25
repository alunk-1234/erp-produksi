# Backend Python ERP

Backend ini masih fondasi, **belum memindahkan seluruh modul ERP ke Python**.
Halaman ERP tetap menggunakan penyimpanan dan Supabase langsung seperti sebelumnya;
endpoint sesi belum dipakai untuk mengamankan modul atau approval. Risiko
konflik dan penimpaan snapshot antarperangkat masih berlaku.
Jangan gunakan backend ini sebagai bukti bahwa alur PO atau sinkronisasi aman.

Jalankan dari root proyek dengan Python 3.10 atau lebih baru:

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.txt
export SUPABASE_URL="https://PROJECT.supabase.co"
export SUPABASE_PUBLISHABLE_KEY="sb_publishable_..."
uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Buka `http://127.0.0.1:8000/`. Gunakan URL proyek dan **publishable key** dari
pengaturan Supabase; jangan gunakan service-role key, secret key, atau kata
sandi. Endpoint `GET /api/health` hanya memeriksa proses API, bukan koneksi
database. `GET /api/session` menerima bearer token Supabase pengguna, memeriksa
sesi ke Supabase Auth, lalu membaca profil aktif dengan token pengguna yang
sama sehingga RLS tetap berlaku. Tidak ada kunci administrator pada backend.

Untuk cloud, atur variabel lingkungan melalui pengelola konfigurasi penyedia,
jalankan `uvicorn backend.app:app --host 0.0.0.0 --port "$PORT"` di belakang
layanan HTTPS, dan layani halaman serta API pada origin yang sama. Jangan
menyimpan kunci atau token dalam repositori atau log. Pastikan pengguna tidak
dapat mengubah role atau status aktifnya sendiri. Lakukan backup, uji staging,
dan selesaikan otorisasi server, konflik snapshot, serta migrasi tiap modul
sebelum mengarahkan pemakaian produksi ke backend ini.
