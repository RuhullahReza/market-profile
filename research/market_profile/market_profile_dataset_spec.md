# Market Profile Dataset — BTCUSDT Daily TPO

Dokumen ini menjelaskan bagaimana dataset "market profile" harian untuk BTCUSDT (Bitcoin terhadap USDT, sebuah stablecoin yang nilainya dipatok setara 1 dolar AS) dibangun, beserta alasan di balik setiap keputusan desainnya. Dataset ini menjadi bahan dasar untuk riset seputar *Auction Market Theory* (AMT) — kerangka analisis yang melihat pergerakan harga sebagai proses lelang dua arah antara pembeli dan penjual.

## 1. Tujuan dan Prinsip Desain

Dataset ini bukan sinyal atau rekomendasi trading. Tujuannya adalah membangun satu kali konstruksi data yang cukup lengkap, sehingga riset-riset AMT ke depan tidak perlu mengolah ulang data mentah setiap kali muncul ide baru. Contoh pertanyaan riset yang seharusnya bisa langsung dijawab dari dataset ini:

- Apakah posisi Initial Balance (rentang harga di jam pertama perdagangan, lihat Section 3) terhadap area nilai hari sebelumnya memengaruhi area nilai yang terbentuk hari ini?
- Apakah ukuran Initial Balance berkaitan dengan seberapa lebar rentang harga sepanjang hari itu?
- Apakah faktor rotasi harga, bentuk distribusi harga, dan pola "single print" (area harga yang hanya disentuh sebentar) bisa menjadi variabel penjelas yang berguna?

Setiap hari perdagangan merangkum proses lelang dua arah — harga yang diterima pasar vs harga yang ditolak. Struktur yang terbentuk hari ini menjadi konteks bagi lelang di hari berikutnya, sehingga data antar-hari saling berhubungan.

Prinsip desain kolom: dataset ini hanya menyimpan angka yang **tidak bisa dihitung ulang** dari kolom lain. Rasio, kategori, dan perbandingan antar hari sengaja tidak disimpan — itu adalah keputusan yang sebaiknya diambil saat riset berlangsung, bukan dipatok sejak awal. Dengan begitu, dataset ini tetap fleksibel dipakai untuk berbagai ide riset baru tanpa perlu dibangun ulang.

## 2. Sumber Data

- **Bursa dan pasangan aset**: Binance USDS-M Perpetual Futures (kontrak futures tanpa tanggal kedaluwarsa), BTCUSDT — hanya satu bursa, tidak digabung dengan bursa lain.
- **Rentang waktu dan detail data**: candle (kline) 30 menit, dari Januari 2020 sampai Juni 2026 (kurang lebih 2.370 hari), disimpan di folder `data/bitcoin/raw/`.
- **Keterbatasan yang diketahui**: ada beberapa hari dengan candle yang hilang (misalnya karena maintenance atau gangguan di bursa, seperti Februari 2021), dan bulan terakhir datanya belum lengkap (masih berjalan). Hari-hari ini tidak dihapus dari dataset — cukup ditandai lewat kolom `n_bars` (lihat Section 8).

## 3. Definisi Satu Hari Perdagangan

| Parameter | Nilai |
|---|---|
| Satu hari (session) | 00:00:00 – 23:59:59 UTC (waktu standar dunia) |
| Ukuran candle | 30 menit |
| Jumlah candle per hari | 48 (diberi nomor urut 0–47) |
| Initial Balance | Jam pertama = candle nomor 0 dan 1 |

Crypto diperdagangkan 24 jam nonstop tanpa jam buka/tutup resmi seperti bursa saham, sehingga tengah malam UTC dipilih sebagai batas hari yang paling netral dan konsisten sepanjang tahun.

**Initial Balance (IB)** adalah rentang harga (tertinggi dan terendah) yang terbentuk pada jam pertama sesi. Dalam AMT, IB dipakai sebagai acuan: kalau harga nanti bergerak jauh melewati rentang ini, itu menandakan potensi tren yang sedang berkembang untuk hari itu.

## 4. Tick Size — Lebar Satu Level Harga

"Tick size" di sini bukan tick minimum dari bursa, melainkan lebar satu kotak/level harga yang dipakai untuk membangun profile harian (lihat Section 5). Nilainya menyesuaikan tingkat volatilitas pasar saat itu, dengan target kira-kira 20 level harga terisi per hari.

Tick size dihitung ulang setiap hari lewat tiga langkah.

**Langkah 1 — Hitung rata-rata rentang harga 14 hari terakhir**

Untuk hari `t`, dihitung rata-rata (harga tertinggi − harga terendah) dari 14 hari **sebelum** hari `t`. Ukuran ini disebut ATR (*Average True Range*, kurang lebih berarti "rata-rata rentang harga"), dan dipakai untuk memperkirakan seberapa lebar pergerakan harga hari ini kemungkinan akan terjadi, berdasarkan histori — bukan tebakan.

Perhitungan ini sengaja hanya memakai data sampai penutupan hari `t−1` (kemarin), tidak pernah mengintip data hari `t` itu sendiri atau hari-hari sesudahnya. Prinsip ini disebut **bebas look-ahead** (bebas "mengintip masa depan"), dan penting supaya dataset ini valid dipakai untuk riset dan simulasi — di dunia nyata, kita memang tidak pernah tahu rentang harga hari ini sebelum hari itu selesai.

Untuk hari pertama dataset (belum ada histori 14 hari sebelumnya), rentang hari itu sendiri dipakai sebagai perkiraan sementara. Hari-hari awal ini masuk periode "bootstrap" (lihat penjelasan di bawah) dan tidak dipakai untuk analisis, sehingga penyimpangan ini tidak berdampak ke hasil riset.

**Langkah 2 — Ubah jadi ukuran tick mentah**

```
tick_mentah(t) = ATR(t) / 20
```

**Langkah 3 — Bulatkan ke salah satu ukuran tick yang tersedia**

| Ukuran tick mentah | Tick size yang dipakai | Kira-kira setara dengan ATR |
|---|---|---|
| < $7,50 | $5 | < $150 |
| $7,50 – $17,49 | $10 | $150 – $350 |
| $17,50 – $37,49 | $25 | $350 – $750 |
| $37,50 – $62,49 | $50 | $750 – $1.250 |
| $62,50 – $87,49 | $75 | $1.250 – $1.750 |
| $87,50 – $174,99 | $100 | $1.750 – $3.500 |
| $175,00 – $374,99 | $250 | $3.500 – $7.500 |
| ≥ $375,00 | $500 | > $7.500 |

Batas antar pilihan tick diambil dari titik tengah dua ukuran tick yang berdekatan. Rentang ini dipilih agar mencakup seluruh sejarah harga Bitcoin di dataset — dari sekitar $3.600 di tahun 2020 sampai sekitar $130.000 di tahun 2026. Saat harga BTC masih rendah, tick harus kecil ($5–$10) supaya jumlah level harga tidak terlalu sedikit; saat harga tinggi, tick harus besar ($100 ke atas) supaya jumlah level tidak meledak jadi ratusan. Tick $75 sengaja ditambahkan untuk mengisi celah antara $50 dan $100. Tick $250 dipilih sebagai angka bulat yang lazim dipakai untuk BTC (bukan $200).

**Kenapa target 20 level per hari, bukan angka yang lebih besar?**

Semakin besar target jumlah level, semakin detail profile harian yang dihasilkan — tapi juga semakin berisiko meleset jauh pada hari dengan lonjakan volatilitas mendadak (misalnya crash atau rally besar). Karena tick size hari ini dihitung dari data 14 hari **sebelumnya** (Langkah 1), ia tidak bisa mengantisipasi lonjakan yang baru terjadi di hari itu sendiri.

Target 40 level per hari sempat dicoba, dan menghasilkan sejumlah hari dengan jumlah level yang sangat ekstrem: hari terburuk mencapai 419 level, dan 97 dari 2.373 hari (sekitar 4%) melebihi 100 level — terlalu sering untuk dianggap kasus langka. Target diturunkan ke 20 sebagai jalan tengah: jumlah hari dengan level ekstrem (di atas 100) turun jadi 17 hari (sekitar 0,7%) dan level tertinggi turun ke 209, dengan konsekuensi jumlah level pada hari normal jadi lebih sedikit (median sekitar 19 level, dibanding 36 pada target lama).

Sejumlah kecil hari akan selalu berpotensi punya jumlah level yang sangat tinggi, berapa pun target yang dipilih — ini bukan cacat konstruksi, melainkan konsekuensi pasar crypto yang kadang bergerak sangat tajam tanpa tanda-tanda sebelumnya. Detail risiko ini dibahas lebih lanjut di Section 12.

**Bootstrap**: 14 hari pertama dataset diberi tanda `bootstrap = True`. Baris-baris ini tetap dihitung dan disimpan seperti biasa, tapi sebaiknya tidak diikutkan saat menganalisis dataset, karena ATR-nya belum memakai histori 14 hari penuh.

## 5. Konstruksi Profile Harga (TPO)

TPO adalah singkatan dari *Time Price Opportunity* — istilah di market profile untuk menandai "pada waktu tertentu, harga sempat berada di level tertentu". Cara membangunnya:

- Satu hari dibagi menjadi 48 candle (lihat Section 3), masing-masing diberi nomor urut.
- Untuk tiap candle, seluruh level harga di antara harga terendah dan tertinggi candle tersebut (dengan jarak antar level = tick size hari itu) dicatat sebagai "disentuh" oleh candle itu.
- `tpo_count` di suatu level harga = jumlah candle yang menyentuh level tersebut sepanjang hari itu.

Aturan tambahan:

- **Bobot sama rata**: setiap candle dihitung sama; tidak ada pembobotan berdasarkan volume transaksi.
- **Grid tetap**: level harga dipatok ke kelipatan tick size dari angka nol (misalnya $0, $50, $100, ... untuk tick $50), bukan dihitung dari harga terendah hari itu. Dengan begini, level harga antar hari yang tick size-nya sama akan selalu sejajar, sehingga mudah dibandingkan antar hari.
- **Asumsi pengisian**: harga dianggap menyentuh seluruh rentang antara terendah dan tertinggi candle tersebut (bukan hanya harga buka/tutup). Ini asumsi standar untuk semua data market profile yang dibangun dari data OHLC (*Open, High, Low, Close* — harga buka, tertinggi, terendah, tutup).

## 6. Point of Control dan Value Area

Dua istilah penting di market profile:

- **Point of Control (POC)** = level harga yang paling banyak disentuh candle sepanjang hari (nilai `tpo_count` tertinggi). Jika ada beberapa level dengan nilai sama tertinggi, dipilih yang paling dekat ke titik tengah rentang harga hari itu.
- **Value Area (VA)** = rentang harga yang mencakup 70% dari seluruh "sentuhan" candle hari itu — area yang dianggap paling banyak diterima pasar. `value_area_high` (VAH) dan `value_area_low` (VAL) adalah batas atas dan bawah area ini.

Value Area dibangun dengan cara berikut, mengikuti konvensi umum software market profile (dikenal sebagai konvensi Dalton/CQG):

1. Mulai dari level POC.
2. Bandingkan total sentuhan dari dua level tepat di atas Value Area saat ini vs dua level tepat di bawahnya.
3. Tambahkan sisi (atas atau bawah) yang totalnya lebih besar ke dalam Value Area.
4. Ulangi sampai Value Area mencakup 70% dari total sentuhan hari itu.

## 7. Rotation Factor — Arah Rotasi Harga

Rotation Factor (RF) mengukur ke arah mana harga "berputar" sepanjang hari — cenderung terus naik, terus turun, atau bolak-balik. Setiap candle dibandingkan dengan candle sebelumnya lewat dua hal:

| Yang dibandingkan | Lebih tinggi dari sebelumnya | Sama | Lebih rendah dari sebelumnya |
|---|---|---|---|
| Harga tertinggi candle | +1 | 0 | −1 |
| Harga terendah candle | +1 | 0 | −1 |

Skor tiap candle berkisar antara −2 sampai +2, dan RF harian adalah jumlah seluruh skor tersebut.

Dua catatan penting:

- Perbandingan dilakukan berdasarkan level pada grid tick (lihat Section 5), bukan harga mentah, sehingga selisih harga yang lebih kecil dari satu tick otomatis dianggap "sama". Dengan begitu RF secara otomatis menyesuaikan diri dengan tingkat volatilitas hari itu.
- Perbandingan hanya dilakukan **dalam hari yang sama**: candle pertama suatu hari tidak dibandingkan dengan candle terakhir hari sebelumnya. Setiap hari dihitung sebagai unit yang berdiri sendiri.

## 8. Penanganan Hari dengan Data Tidak Lengkap

Hari dengan jumlah candle kurang dari 48 (karena maintenance bursa, gangguan teknis, atau bulan terakhir dataset yang belum selesai) tetap diproses apa adanya dan tetap disimpan sebagai baris data. Keputusan untuk mengecualikan hari semacam ini dari analisis diserahkan kepada peneliti yang memakai dataset, bukan diputuskan di tahap pembuatan dataset. Kolom `n_bars` menandakan berapa banyak candle yang tersedia untuk hari itu, sehingga bisa dipakai untuk memfilter jika diperlukan.

## 9. Struktur Output — Dua Berkas

Dataset ini terdiri dari dua berkas CSV yang saling berhubungan lewat kolom `date`.

Alasan dipecah jadi dua: satu hari bisa punya beberapa area "single print" (area harga yang hanya disentuh oleh satu candle sepanjang hari) — hari yang tenang bisa nol area seperti ini, hari dengan pergerakan tren kuat bisa punya 3–4 area terpisah. Karena jumlahnya berbeda-beda tiap hari, data ini tidak cocok dipaksakan jadi satu baris per hari.

### 9.1 `daily.csv` — satu baris per hari

| Kelompok | Kolom | Penjelasan |
|---|---|---|
| **Identitas & kualitas data** | `date` | Tanggal (UTC) |
| | `n_bars` | Jumlah candle yang tersedia hari itu (48 = lengkap) |
| | `tick_size` | Tick size yang dipakai hari itu (Section 4) |
| | `atr` | Nilai ATR yang dipakai untuk menentukan tick size hari itu — disimpan supaya angka-angka dalam dolar bisa dibandingkan secara adil antar era harga yang berbeda |
| | `bootstrap` | Bernilai benar (True) untuk 14 hari pertama dataset (Section 4) |
| **Harga harian (OHLC)** | `open`, `high`, `low`, `close` | Harga buka, tertinggi, terendah, dan tutup hari itu |
| **Initial Balance** | `ib_high`, `ib_low` | Harga tertinggi dan terendah pada jam pertama (candle 0–1) |
| **Waktu kejadian** | `bar_of_high`, `bar_of_low` | Nomor urut candle (0–47) saat harga tertinggi/terendah hari itu pertama kali tercatat |
| | `first_ib_break_bar` | Nomor urut candle pertama yang menembus batas Initial Balance; kosong jika tidak pernah ditembus |
| | `first_ib_break_side` | Arah penembusan: `up` (ke atas), `down` (ke bawah), `both` (dua-duanya sekaligus di candle yang sama), atau kosong |
| **Point of Control & Value Area** | `poc`, `vah`, `val` | Lihat Section 6 |
| | `tpo_total` | Total jumlah "sentuhan" candle di seluruh level harga hari itu |
| | `tpo_above_poc`, `tpo_below_poc` | Jumlah sentuhan di atas / di bawah POC — menunjukkan apakah profile harinya condong ke atas atau ke bawah |
| | `poc_tpo_count` | Jumlah sentuhan tepat di level POC — makin tinggi, makin "runcing" bentuk profile-nya |
| **Bentuk profile** | `profile_levels` | Jumlah level harga yang tersentuh minimal sekali sepanjang hari |
| | `tpo_mean` | Rata-rata harga level, dengan bobot jumlah sentuhan |
| | `tpo_skew` | Ukuran kemiringan bentuk profile: angka negatif berarti profile lebih "berat" di bagian atas, angka positif berarti lebih "berat" di bagian bawah, dan angka mendekati nol berarti bentuknya cenderung simetris |
| | `single_print_levels_total` | Total jumlah level "single print" hari itu — rinciannya ada di berkas kedua |
| **Rotasi harga** | `rotation_factor` | Total skor rotasi sepanjang hari (Section 7) |
| | `rotation_factor_h1`, `rotation_factor_h2` | Skor rotasi untuk paruh pertama (00:00–11:59 UTC) dan paruh kedua (12:00–23:59 UTC) hari itu |
| **Volume transaksi** | `volume_total`, `quote_volume` | Total volume transaksi hari itu, dalam satuan BTC dan dalam satuan USDT |

### 9.2 `single_print_runs.csv` — satu baris per area "single print"

Area "single print" bisa muncul di ujung profile (disebut *tail*, biasanya menandakan harga yang ditolak pasar dengan cepat) atau di tengah profile (disebut *gap*, bisa menandakan dua kelompok harga yang terpisah). Keduanya adalah bentuk data yang sama, hanya beda posisi, sehingga disimpan dalam satu berkas dan dibedakan lewat kolom `position`.

| Kolom | Penjelasan |
|---|---|
| `date` | Kunci penghubung ke `daily.csv` |
| `run_low`, `run_high` | Batas bawah dan atas area ini |
| `level_count` | Berapa banyak level harga yang termasuk area ini |
| `position` | `upper_tail` (menempel di ujung atas profile), `lower_tail` (menempel di ujung bawah), atau `body` (di tengah, dikelilingi level yang disentuh lebih dari satu candle) |
| `bar_printed` | Nomor urut candle yang mencetak area ini |
| `tpo_above`, `tpo_below` | Jumlah level (bukan jumlah sentuhan) yang disentuh lebih dari satu candle, di atas / di bawah area ini — informasi dasar untuk menilai apakah hari itu punya dua kelompok harga yang terpisah |

Seluruh area single print disimpan, termasuk yang panjangnya cuma satu level. Keputusan untuk mengabaikan area yang terlalu kecil (misalnya "abaikan jika kurang dari 2 level") diserahkan ke tahap riset, bukan ditentukan di sini.

### 9.3 Yang Sengaja Tidak Disimpan

Beberapa hal berikut sengaja tidak disimpan karena bisa dihitung sendiri dari kolom-kolom di atas, atau karena membutuhkan ambang batas yang sebaiknya ditentukan sesuai kebutuhan riset:

- Klasifikasi jenis hari (misalnya "hari tren", "hari normal", "hari netral") beserta ambang batasnya
- Kategori lebar Initial Balance (sempit/sedang/lebar) dan posisinya secara persentil
- Rasio perluasan rentang harga, posisi harga tutup/buka relatif terhadap hari itu
- Hubungan antar hari (posisi terhadap Value Area kemarin, celah harga, tumpang tindih Value Area) — bisa dihitung dengan menggabungkan baris-baris `daily.csv` sesuai kebutuhan riset

## 10. Kriteria Pemeriksaan Kualitas Data

Sebelum dataset ini dipakai untuk riset, seluruh baris data sebaiknya memenuhi pemeriksaan berikut:

1. `val ≤ poc ≤ vah`, dan seluruh Value Area berada di dalam rentang `[low, high]` hari itu
2. Initial Balance (`ib_low`, `ib_high`) berada di dalam rentang `[low, high]` hari itu
3. Nilai absolut `rotation_factor` tidak melebihi 2 × (jumlah candle − 1)
4. Total `level_count` per tanggal di `single_print_runs.csv` sama dengan `single_print_levels_total` di `daily.csv`
5. `profile_levels × tick_size` tidak melebihi (rentang harga hari itu + 2 × tick_size)
6. `tpo_above_poc + tpo_below_poc + poc_tpo_count` sama dengan `tpo_total`
7. Jumlah level per hari umumnya berada di kisaran 14–35 (konsisten dengan target 20 level/hari) — sebagian kecil hari (sekitar 0,7%, lihat Section 4) wajar berada jauh di luar kisaran ini karena lonjakan volatilitas yang tidak bisa diprediksi sebelumnya, sehingga pemeriksaan ini bersifat indikatif, bukan syarat mutlak
8. Tidak ada duplikat waktu candle dan tidak ada candle di luar batas satu hari (00:00–23:59 UTC)

## 11. Rencana Pemeriksaan

**Tahap wajib (berurutan):**

1. Periksa data mentah: hitung jumlah candle per hari, buat daftar hari yang tidak lengkap, pastikan urutan waktunya benar.
2. Bangun profile TPO dan kedua berkas output untuk seluruh periode data.
3. Jalankan kedelapan pemeriksaan kualitas pada Section 10.
4. Bandingkan secara visual 5–10 hari yang dikenal ekstrem (misalnya crash 12 Maret 2020, 19 Mei 2021) dengan chart market profile dari sumber lain — apakah POC, Value Area, dan area single print-nya masuk akal?
5. Lihat ringkasan distribusi: sebaran jumlah level per hari, perubahan tick size dari waktu ke waktu (sebagai gambaran rezim volatilitas), dan sebaran rotation factor (secara keseluruhan seharusnya simetris di sekitar nol).

**Tahap opsional (uji sensitivitas, setelah dataset selesai dibangun):**

| Parameter | Nilai default | Alternatif yang bisa dicoba |
|---|---|---|
| Jendela waktu ATR | 14 hari | 7 atau 20 hari |
| Target level per hari | 20 | 30 atau 40 |
| Cara membangun Value Area | Ekspansi dua level sekaligus | Ekspansi satu level |
| Sumber harga tertinggi/terendah untuk Rotation Factor | Grid TPO | Harga mentah |

## 12. Risiko dan Batasan yang Perlu Diperhatikan

- **Harga Bitcoin berubah drastis sepanjang waktu**: semua ukuran dalam dolar (lebar Initial Balance, lebar Value Area, rentang harga harian) tidak bisa dibandingkan langsung antara era harga $3.600 dan era $130.000. Selalu bandingkan menggunakan kolom `atr` untuk menormalkan angka dolar ke skala yang setara.
- **Pergantian tick size**: pada hari-hari di sekitar pergantian tick size, jumlah level harga ikut berubah, sehingga perbandingan profile antar hari-hari itu jadi kurang setara. Pertimbangkan hal ini saat melakukan riset di sekitar periode pergantian.
- **Asumsi pengisian harga**: dataset ini mengasumsikan harga menyentuh seluruh rentang tertinggi-terendah tiap candle. Pada candle dengan pergerakan sangat cepat (misalnya saat crash), asumsi ini bisa melebih-lebihkan seberapa lama pasar benar-benar "menerima" harga di level tersebut.
- **Data dari satu bursa saja**: struktur profile di Binance Perpetual Futures bisa berbeda dari gabungan seluruh pasar (bursa spot maupun bursa derivatif lain). Kesimpulan riset dari dataset ini berlaku untuk data Binance, belum tentu berlaku universal.
- **Hari dengan likuidasi besar-besaran**: hari dengan gelombang likuidasi paksa (*leverage cascade*) akan menghasilkan profile yang ekstrem (tipis, dengan area single print yang panjang). Ini adalah informasi pasar yang valid dan sengaja tidak dihapus atau "dihaluskan" dari dataset.
- **Sebagian kecil hari akan tetap punya jumlah level yang sangat tinggi**: seperti dijelaskan di Section 4, sekitar 0,7% hari (17 dari 2.373 hari pada saat dokumen ini ditulis) akan punya `profile_levels` di atas 100, karena rentang harga hari itu jauh melampaui perkiraan dari histori 14 hari sebelumnya. Ini karakteristik pasar yang memang tidak bisa diprediksi sebelumnya, bukan kesalahan konstruksi dataset — jangan mencoba menghilangkannya sepenuhnya, karena itu hanya bisa dicapai dengan mengorbankan ketelitian profile pada mayoritas hari normal.
