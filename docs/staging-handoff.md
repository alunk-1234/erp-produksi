# Staging Handoff — ERP Produksi Backend

- **Repository:** `alunk-1234/erp-produksi`
- **Branch:** `feature/python-backend-foundation`
- **Commit:** `cd86e63`
- **Platform:** Render (Blueprint: `erp-produksi-backend-staging`)
- **Service Name:** `erp-produksi-staging`
- **Service ID:** `srv-dcn6mksipgvc73bh5v4g`
- **Runtime / Plan / Region:** Python 3 / `0.5c-512mb` / Oregon
- **Base URL:** `https://erp-produksi-staging.onrender.com`
- **Health Check URL:** `https://erp-produksi-staging.onrender.com/api/health`
- **Tanggal Verifikasi:** 25 Desember 2026

## Konfigurasi Environment (Tanpa Rahasia)

| Key | Sumber / Format | Catatan Keamanan |
| :--- | :--- | :--- |
| `SUPABASE_URL` | `https://zbzwjlokgdfnnxgcdyke.supabase.co` | URL proyek polos (tanpa `/rest/v1/` dan tanpa format Markdown) |
| `SUPABASE_PUBLISHABLE_KEY` | Publishable key (`sb_publishable_...`) dari Supabase Dashboard | Dilarang menaruh `sb_secret_*`, `service_role`, atau database password di repo/docs |

## Verifikasi Terakhir

- Perintah:

```powershell
curl.exe -i https://erp-produksi-staging.onrender.com/api/health
