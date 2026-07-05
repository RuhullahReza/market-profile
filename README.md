# Market Profile

Riset berbasis statistik seputar **Market Profile** dan **Auction Market Theory (AMT)**, dengan fokus pada Bitcoin (BTCUSDT perpetual futures, Binance). Repo ini berisi kode konstruksi dataset, notebook eksplorasi, dan dokumen spesifikasi untuk setiap riset yang dilakukan.

## Setup Project

**Prasyarat**: Python 3.11+ dan Git.

1. **Clone repository**

   ```bash
   git clone <repo-url>
   cd market-profile
   ```

2. **Buat virtual environment**

   ```bash
   python -m venv .venv
   ```

   Aktifkan:

   ```bash
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1

   # Windows (Git Bash) / macOS / Linux
   source .venv/bin/activate  # atau: source .venv/Scripts/activate di Git Bash
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Unduh data mentah**

   Data klines tidak disertakan di repo (lihat `.gitignore`) — unduh langsung dari Binance:

   ```bash
   python script/download_binance_data.py
   ```

   Argumen opsional (simbol, interval, rentang bulan) tersedia — jalankan `python script/download_binance_data.py --help` untuk detail.

5. **Jalankan notebook**

   ```bash
   jupyter notebook research/market_profile/market_profile.ipynb
   ```

## Struktur Folder

```
script/     Python script pendukung (mis. pengunduhan data mentah dari Binance)
research/   Satu subfolder per topik riset, masing-masing berisi:
              - spesifikasi riset (.md)
              - notebook konstruksi/eksplorasi (.ipynb)
              - hasil riset lain (ringkasan, catatan, dsb.)
data/       Data mentah dan data hasil olahan
              - data/<aset>/raw/   candle mentah dari exchange
              - data/<aset>/tpo/   dataset hasil konstruksi (mis. daily.csv, single_print_runs.csv)
```

Data tidak disimpan di git (lihat `.gitignore`) — folder `data/` dibangun ulang lewat script di `script/` dan notebook di `research/`.

## Daftar Riset

| Riset | Deskripsi |
|---|---|
| [Market Profile Dataset — BTCUSDT Daily TPO](research/market_profile/market_profile_dataset_spec.md) | Spesifikasi konstruksi dataset market profile harian (TPO, Point of Control, Value Area, Rotation Factor, dll.) dari data candle 30 menit, sebagai fondasi riset AMT selanjutnya. |
