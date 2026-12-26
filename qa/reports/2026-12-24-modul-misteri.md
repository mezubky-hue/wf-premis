# QA: modul misteri dan perintah new/status/export

Tanggal: 2026-12-24.

## Perubahan
- `docs/genres/misteri.md`, `templates/MISTERI.md`, pengaturan `modul`, gerbang validator untuk misteri.
- `check.py new`, `status`, `export` (prompt siap tempel untuk wf-story).
- Sumber baru di `docs/techniques.md`; prompt cepat di `prompts/start.md`; README.
- Premis misteri draf (menunggu K1).

## Pemeriksaan
- `python3 scripts/check.py all`: lolos.
- Selftest: 5 mutasi misteri dan 1 kontrol positif baru; tidak ada gerbang lama yang dilonggarkan.

## Tinjauan independen premis
Agen konteks baru menemukan 8 masalah logika (3 kritis, 3 tinggi, 2 sedang). Draf direvisi dan lima panduan uji ditambahkan ke modul. Revisinya belum ditinjau ulang secara independen.

## Batas
- Validator memeriksa struktur, bukan apakah teka-teki bisa dipecahkan.
- `new`, `status`, `export` diuji manual, tidak tercakup selftest.
- Tata kelola air desa dan jalur calo belum diriset.

## Lanjutan 2026-12-26
- Atas instruksi operator ("putuskan langsung yang bestpractice"): default `mode` menjadi `auto` (K3 dan poin dibuang tetap milik operator), poin 6 premis diamendemen, K1 dan K2 (C2) diputuskan.
- Tinjauan independen kedua atas revisi: 6 temuan (2 kritis, 3 tinggi, 1 sedang), semuanya direvisi; hasil revisi ini tidak ditinjau lagi.
- Batas "Revisinya belum ditinjau ulang" di atas digantikan oleh catatan ini.
