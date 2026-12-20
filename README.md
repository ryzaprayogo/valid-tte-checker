# 🔎 valid-tte-checker

Alat baris perintah sederhana untuk mendeteksi dan memeriksa tanda tangan elektronik **yang tertanam di PDF**. Alat ini menampilkan penandatangan dari sertifikat, waktu yang dicantumkan, algoritma ringkasan, integritas byte, pemeriksaan kriptografis, kepercayaan sertifikat, dan cakupan tanda tangan.

## 🧰 Kebutuhan

- Python 3.10 atau lebih baru
- `pip` dan modul `venv` untuk pemasangan
- Bash atau shell POSIX untuk skrip `.sh`

## ⚙️ Pasang

**Cara mudah (Linux/macOS):** jalankan skrip. Saat pertama dipakai, skrip membuat lingkungan Python lokal dan memasang dependensi dari `requirements.txt`:

```sh
./tte-check.sh dokumen.pdf
```

**Cara manual:**

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python tte_check.py dokumen.pdf
```

Pada Windows, gunakan cara manual; berkas `.sh` ditujukan untuk Linux/macOS atau WSL.

## 🚀 Contoh penggunaan

```sh
python tte_check.py surat.pdf
./tte-check.sh surat.pdf
python tte_check.py --json surat.pdf
./tte-check.sh --json surat.pdf
python tte_check.py dokumen-a.pdf dokumen-b.pdf
./tte-check.sh --json dokumen-a.pdf dokumen-b.pdf
```

Tambahkan `--json` untuk keluaran JSON yang mudah dibaca program lain. Opsi ini bisa ditulis sebelum atau sesudah nama file. Contoh ringkas:

```json
{
  "file": "surat.pdf",
  "signature_found": true,
  "signature_count": 1,
  "signatures": [{ "signer": "Common Name: Contoh Penandatangan", "cryptographic_validity": true, "certificate_trusted": false }]
}
```

JSON menyertakan array `results`, satu objek untuk setiap file, beserta catatan batasan. Pemeriksaan batch terus berjalan jika satu file gagal, sehingga hasil file lain tetap tersedia.

**Kode keluar:** `0` bila semua file berhasil dibaca dan bertanda tangan; `1` bila setidaknya satu file berhasil dibaca tetapi tidak bertanda tangan (dan tidak ada file gagal); `2` bila setidaknya satu file hilang, bukan PDF, atau gagal dibaca. Jika ada kegagalan, `2` berlaku walau ada file lain tanpa tanda tangan.

Contoh keluaran bila tanda tangan ditemukan:

```text
Tanda tangan tertanam: ditemukan (1)

Tanda tangan #1
Kolom: Signature1
Penandatangan (sertifikat): Common Name: Contoh Penandatangan
Waktu yang dicantumkan: 2026-01-02 03:04:05+00:00
Format: PDF CMS (/adbe.pkcs7.detached)
Digest: sha256
Integritas byte: True
Validitas kriptografis: True
Sertifikat tepercaya: False
Cakupan dokumen: ENTIRE_FILE
```

Nilai contoh di atas hanya ilustrasi; keluaran nyata mengikuti isi PDF dan sertifikatnya. Kode keluar `0` berarti tanda tangan ditemukan dan dibaca, `1` berarti tidak ditemukan, dan `2` berarti input tidak dapat diproses atau format tidak didukung.

## 🧭 Arti hasil dan batasan

- **Tanda tangan ditemukan** berarti PDF memuat struktur tanda tangan. Itu sendiri belum membuktikan tanda tangannya valid.
- **Integritas byte** dan **validitas kriptografis** melaporkan hasil pemeriksaan tanda tangan oleh pyHanko. Periksa juga cakupan: dokumen dapat memiliki perubahan setelah penandatanganan.
- **Sertifikat tepercaya** menunjukkan apakah rantai sertifikat dapat dipercaya oleh konteks validasi yang digunakan. Versi ini tidak memasang trust store tepercaya nasional/PSrE, sehingga sertifikat yang valid secara kriptografis tetap biasanya tidak terverifikasi sebagai tepercaya.
- Waktu adalah waktu yang **dicantumkan dokumen**, bukan stempel waktu tepercaya yang dijamin.
- Alat ini tidak menghubungi layanan PSrE, tidak memeriksa pencabutan sertifikat secara daring, dan tidak menetapkan keabsahan hukum atau status tersertifikasi PSrE.
- Hanya PDF dengan tanda tangan tertanam yang didukung. Berkas tanda tangan terpisah seperti `.p7s` belum didukung.

## 🧪 Tes

Tes membuat PDF tanpa tanda tangan dan PDF bertanda tangan dengan sertifikat uji self-signed sementara. Kunci dan sertifikat sintetis dibuat di folder sementara saat tes berjalan, tidak disimpan dalam repositori.

```sh
python3 -m pip install -r requirements-test.txt
python3 -m unittest discover -s tests -v
```

## 📄 Lisensi

MIT. Lihat [LICENSE](LICENSE).
