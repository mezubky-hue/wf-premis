# wf-premis

Workflow pengembangan premis untuk agen atau model AI apa pun. Dari premis mentah (misalnya 6 poin) menjadi dosier yang terdiagnosis, diperdalam, diuji tekan, dan siap diserahkan ke workflow cerita (mis. `wf-story`). Mendukung banyak premis sekaligus dengan pagar pembatas: premis tidak bercampur kecuali **Linked** oleh operator.

Instruksi untuk agen ditulis dalam bahasa Inggris agar efisien; semua hasil yang dibaca manusia berbahasa Indonesia (`output-language`, default `id`).

## Mulai

1. Salin prompt "Develop a premise" dari [`prompts/start.md`](prompts/start.md), isi premis Anda, kirim ke agen.
2. Agen membaca [`AGENTS.md`](AGENTS.md) lalu [`WORKFLOW.md`](WORKFLOW.md) dan bekerja di `premises/<id>/`.
3. Anda memutuskan di tiga titik: K1 (terima premis terkini), K2 (pilih cabang), K3 (serah terima).

## Cara cepat

Cukup kirim ke agen: `Buat premis <genre> dari ide ini: ...` (prompt lengkap di [`prompts/start.md`](prompts/start.md)). Agen yang menjalankan perintahnya:

```bash
python3 scripts/check.py new <slug> ide.txt --modul misteri   # folder, nomor poin, hash
python3 scripts/check.py status premises/<id>                 # posisi dan langkah berikutnya
python3 scripts/check.py export premises/<id>                 # prompt siap tempel untuk wf-story
```

Genre misteri memakai [`docs/genres/misteri.md`](docs/genres/misteri.md): kebenaran dulu, tersangka, petunjuk, dan uji keadilan bagi pembaca.

## Alur

| Tahap | Hasil |
|---|---|
| P0 Intake | Premis asli terkunci hash, bernomor |
| P1 Diagnose | Rubrik 8 dimensi dan temuan |
| P2 Clarify | Premis terkini, logline, tabel jejak per poin |
| P3 Deepen | 8 elemen pendalaman |
| P4 Explore | Cabang arah dengan sumbu berbeda |
| P5 Stress-test | Uji tekan 5 atau 8 pertanyaan |
| P6 Handoff | Ringkasan dan bahan untuk `wf-story` |

## Banyak premis dan pagar

- Satu folder per premis: `premises/<YYYYMMDD-HHmmss-slug>/` berisi `PREMISE.md`, `ANALISIS.md`, `PENGEMBANGAN.md`, `HANDOFF.md`.
- Agen hanya membuka folder premis aktif; tidak menyebut id atau isi premis lain.
- Hubungan antarpremis hanya sah sebagai baris di [`links.md`](links.md) atas instruksi eksplisit operator (arah, jenis, cakupan, kutipan perintah). Konten yang dipakai ditandai `[link:Lxx]`.
- `python3 scripts/check.py isolation` mendeteksi kebocoran: id premis lain, baris panjang identik, tag tanpa tautan.

## Pengaturan

Lihat [`config/defaults.md`](config/defaults.md): `output-language`, `mode` (checkpoint/auto), `depth`, `branches`, `research`. Timpa per premis di front matter `PREMISE.md`.

## Validasi

```bash
python3 scripts/check.py all          # repo + semua premis + isolasi + selftest mutasi
python3 scripts/check.py hash premises/<id> --write   # kunci hash premis asli (P0)
```

Hanya butuh Python 3 (stdlib). Contoh lengkap: [`examples/`](examples/) berisi dua premis berbeda yang lolos validator. Metode: [`docs/method.md`](docs/method.md); sumber: [`docs/techniques.md`](docs/techniques.md); laporan QA: `qa/reports/`.

`premises/` ikut ter-commit secara default; tambahkan `premises/*` ke `.gitignore` bila premis Anda privat.
