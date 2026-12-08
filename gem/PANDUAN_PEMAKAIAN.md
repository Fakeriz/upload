# Stack Free Trial Google AI Pro

## Apa fungsinya

Memindai seluruh free trial Google AI Pro yang masih tersedia di akun Google target, mengurutkannya berdasarkan durasi (terpendek di depan, terpanjang di belakang), lalu memasukkan semuanya ke dalam satu kasir Play Store untuk diaktifkan sekaligus.

**Tagihan hari ini: Rp 0 / US$0.00**

## Cara pemakaian

1. Jalankan emulator (sudah **ROOT**, sudah terpasang **Google One** & **Play Store**, dan sudah punya metode pembayaran).
2. Login **1 akun Google target** yang **belum memiliki langganan Google One aktif sama sekali**.
3. Klik dua kali **`02_Aktifkan_Stack_Trial_Pro.bat`** (atau jalankan `01_Scan_Trial_Saja.bat` dulu bila hanya ingin cek SKU yang tersedia).
4. Skrip akan menampilkan daftar perangkat online — salin dan tempel serial perangkatmu (misalnya `127.0.0.1:16384`).
   > Jika ada lebih dari satu perangkat online, serial **wajib** dimasukkan agar tidak salah mengeksekusi akun.
5. Periksa hasil pindaian, lalu cek di layar kasir Play bahwa **tagihan hari ini Rp 0 / US$0.00**.
6. Di emulator, ketuk **[Langganan / Subscribe]**.
7. Akan muncul halaman konfirmasi akhir -> **ketuk [Langganan / Subscribe] sekali lagi**.
8. Tunggu status **"Sedang memproses"** selesai (**jangan putus internet selama ~15 detik ini**).

## Hasil uji penulis asli (2026-12-04, akun region US)

```text
g1.play.2tb.ai.student   berakhir 2027-12-04   12 bulan
g1.2tb.ai.6months_eft    berakhir 2027-06-04    6 bulan
g1.2tb.ai.4months_eft    berakhir 2027-04-04    4 bulan
g1.play.2tb.ai           berakhir 2027-03-04    3 bulan
g1.2tb.ai.2months_eft    berakhir 2027-02-04    2 bulan
────────────────────────────────────────────────────────
Tagihan hari ini         US$0.00
Paket Google One         Google AI Pro (5 TB)
Kuota penyimpanan        5 TB (sebelumnya 15 GB)
```

## Cara kerjanya

`BillingFlowParams.setProductDetailsParamsList()` menerima **beberapa** `ProductDetailsParams` sekaligus.
Dengan memasukkan semua SKU free trial yang masih valid ke satu permintaan `launchBillingFlow` (`oldToken = ""`, `keep = False`), Play Store memproses semuanya dalam satu transaksi senilai Rp 0 / $0.00.

> **Penting:** Skrip ini **tidak** memakai `SubscriptionProductReplacementParams` (`subscriptionProductReplacementParamsList`), sehingga tidak bentrok dengan Play Store versi `54.8.12-31` di MuMu.

## Syarat penyaringan trial

Offer free trial memiliki **2 fase** (`phases[0]` gratis + `phases[1]` harga reguler setelah trial habis), bukan 1 fase:

```python
phases = row.get("phases")
if phases and int(phases[0].get("micros") or -1) == 0:
    # phases[0] adalah masa gratis, phases[1] tarif berbayar berikutnya
```

## Masalah umum & solusi

| Gejala | Penyebab | Penanganan |
|---|---|---|
| Kasir menampilkan "dan N lainnya" | Normal, UI kasir hanya menampilkan maksimal 3 baris | Abaikan, semua item sudah terpilih |
| Setelah ketuk Langganan muncul tombol Langganan lagi | Itu halaman konfirmasi akhir Play Store | Ketuk sekali lagi |
| "Sedang memproses" -> "Tidak ada koneksi internet" | Koneksi putus saat proses transaksi (~15 detik) | Ulangi dengan jaringan stabil |
| "Terjadi kesalahan di pihak kami" | Sisa popup kegagalan sebelumnya | Tekan tombol Kembali (Back), lalu coba lagi |
| Tanggal batal tertulis paling dekat | Play menampilkan batas pembatalan item terpendek | Normal |
| Beranda Google One masih tertulis "15 GB" | Cache aplikasi Google One | Force stop Google One & hapus cache, lalu buka lagi |

## Pengelolaan setelah aktif

Semua trial yang aktif **diperpanjang secara terpisah** sesuai jadwal habis masing-masing.
Agar tidak terpotong biaya saat masa gratis habis, buka **Play Store -> Pembayaran & langganan -> Langganan**, lalu **batalkan satu per satu sebelum tanggal jatuh tempo masing-masing** (membatalkan langganan tidak langsung menghilangkan akses sampai masa trial berakhir).

## Prasyarat

- Windows + Python 3.9+ + `frida>=16,<17`
- Emulator Android (MuMu / LDPlayer) dalam kondisi **ROOT** & **ADB debugging** aktif
- Terpasang **Google One** & **Play Store** dengan metode pembayaran terhubung
- Koneksi internet stabil ke Google (khususnya 15 detik saat konfirmasi)
- Akun Google **tidak sedang memiliki langganan Google One aktif**

## Daftar kandidat SKU trial

- `g1.2tb.ai.18months_eft`, `15months_eft`, `12months_eft`, `9months_eft`, `6months_eft`, `4months_eft`, `3months_eft`, `2months_eft`, `1month_eft`, `subs_variant`
- `g1.5tb.ai.12months_eft`, `g1.5tb.ai.6months_eft`
- `g1.30tb.ai.12months_eft`
- `g1.play.2tb.ai`, `g1.play.2tb.ai.student`, `g1.play.ai`
- `g1.ai.2tb.12months_eft`, `g1.ai.5tb.12months_eft`, `g1.gemini.2tb.12months_eft`

Ketersediaan tiap akun berbeda-beda; SKU yang pernah dipakai atau tidak ditawarkan ke akun/region tersebut otomatis dilewati oleh skrip.
