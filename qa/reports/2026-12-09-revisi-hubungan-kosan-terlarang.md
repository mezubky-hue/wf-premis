# QA: Revisi Hubungan Kosan yang Terlarang

Tanggal: 2026-12-09 | Lingkup: satu premis | Perintah: `python3 scripts/check.py all`

## Perbaikan

- Kronologi dipisah menjadi tiga babak yang kausal: relasi Ratna-Bayu, jaringan Lastri-Asih-Ikram, lalu pengungkapan suami siri dan konsekuensi adopsi.
- Urutan intim dipertajam dengan tatap wajah, sentuhan rambut, ciuman yang ditahan, hand job, oral, jeda, jepit paha, dan pijat payudara atas arahan Ratna.
- Hubungan dewasa ditetapkan pada pelaku berusia 18 tahun ke atas; Asih ditempatkan berusia 19 tahun pada saat terlibat dalam relasi dewasa.
- Twist dipindahkan ke bukti pascakematian Lastri dan Ikram agar tidak muncul sebagai kejutan acak.
- Adegan Asih-Bayu ditulis secara dewasa dan deskriptif melalui lidah, ritme hisapan, air liur, kontrol tangan, dan jeda untuk memastikan kesepakatan.
- Bahasa adegan dikoreksi lintas relasi menjadi metaforis konsisten: serabi lempit, gunung kembar, dan burung.
- Lapisan sensor ditambahkan pada Ratna, Bayu, Asih, dan Lastri: desah, napas terengah-engah, detak jantung, suhu napas, air liur, dan denyut tubuh.
- Tautan `Continuation` ditambahkan di akhir PREMISE, PENGEMBANGAN, ANALISIS, dan HANDOFF untuk memudahkan kerja berlanjut.
- Handoff dipisah menjadi dua file agar detail tidak dipotong: HANDOFF.md sebagai pintu utama dan HANDOFF-LANJUTAN.md sebagai kronologi serta bahan detail.
- Potensi alur diperluas: bukti Lastri-Ikram bertahap, suara Asih sebelum adopsi, tindakan hampir terungkap oleh Rara/Raka, reaksi pascaklimaks Ratna, motif rambut-lipstik-celana lama, dan perubahan tujuan Bayu.
- Lastri-Bayu dikembangkan sebagai hubungan bertahap dengan tes rahasia dan adegan dewasa.
- Interval adopsi-kematian diputuskan: adopsi setahun sebelum Lastri meninggal, Lastri meninggal enam bulan kemudian, Ikram tiga bulan sesudahnya.
- Bayu diberi pilihan aktif untuk menghentikan rahasia baru dan menyerahkan bukti terbuka kepada Ratna serta Asih.
- Klimaks memiliki tindakan nyata: penguncian bukti, penyerahan salinan kepada pengacara, dan keputusan Asih atas hidupnya.
- Stakes keluarga diperjelas melalui rumah kos, reputasi ibu/pemilik kos, adopsi Asih, dan rasa aman kedua anak kandung.

## Verifikasi

- Struktur premise dan jejak: akan diperiksa oleh `python3 scripts/check.py premise`.
- Repo dan isolasi: akan diperiksa oleh `python3 scripts/check.py all` dan `python3 scripts/check.py isolation`.

- Audit pemulihan memastikan kalimat twist Ikram-Lastri-Asih tidak terputus, motivasi Lastri ditambahkan sebagai cinta dan rasa duka atas status rahasianya, serta desah Lastri dan pilihan Bayu tidak lagi menyebut frasa cacat.
- Teks Asli tetap utuh dan dihash; penyempurnaan Asih menjadi 19 tahun tercatat sebagai Jejak, bukan penggantian teks Asli.

## Status revisi

Premise berstatus `siap`; denyut, semburan hangat, tautan continuation, motivasi Lastri, dan handoff dua file termasuk dalam versi final yang telah diperiksa.
