# Market Finding Studio

Screenshot paket data tiap provider -> tabel perbandingan -> Excel (format sama seperti file W1).

## Menjalankan
Windows: klik dua kali `jalankan.bat` (pertama kali perlu internet untuk memasang paket).
Manual:

    pip install -r requirements.txt
    streamlit run app.py

## Alur
1. Pilih periode di kiri (ketik W2 lalu Enter untuk periode baru).
2. Buka tab kategori, taruh screenshot di kotak provider, klik **Baca Screenshot**.
3. Periksa angkanya, perbaiki langsung di tabel. Lihat tab Perlu Dicek, Duplikat Digabung, Kelengkapan Provider.
4. Klik **Unduh Excel Lengkap** di kiri.

## Aturan tabel (core/table.py)
- Validity sampai 14 hari = SACHET menurut hari. Di atas 14 hari = MONTHLY menurut harga.
- 50.000 masuk 0-50K; 75.000 masuk 75-100K; 100.000 dan 150.000 masuk 100-150K.
- Hijau = Rp/GB terendah di band itu, pink = terendah kedua, dibandingkan ke semua provider. Nilai sama, warna sama.
- Duplikat = provider, harga, kuota, dan masa berlaku sama. Hanya ditulis sekali.
- Paket per jam: jam dibagi 24 (6 jam = 0,25).
- Purple = AXIS, Blue = XL, Red = Telkomsel, Baby Blue = by.U (ubah di PROV).

OCR berjalan di laptop, tanpa API key, gambar tidak dikirim ke mana pun. Data tersimpan otomatis di `data/market_finding.db`.
