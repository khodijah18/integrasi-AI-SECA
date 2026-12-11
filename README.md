 REST API berbasis Flask yang bertugas mengambil data telemetri sensor dari MySQL (atau data simulasi saat pengujian), menghitung fitur, menjalankan model machine learning yang sudah dilatih sebelumnya, mengevaluasi aturan penyiraman serta peringatan dini, lalu mengirim hasilnya dalam format JSON ke website.

## Alur Kerj a

```text
ESP32 (node1, node2) -> ThingSpeak / MQTT -> MySQL -> Flask API (Cloud Panel) -> JSON -> Website
```

Model yang dipakai bersifat statis (dilatih terpisah di Google Colab), sehingga server API hanya melakukan inferensi tanpa melatih ulang model secara otomatis.

## Ringkasan Model & Aturan

1. **Prediksi kelembapan tanah 10 cm (1 jam ke depan):** Regresi menggunakan Decision Tree / Random Forest (`model_sm10.joblib`), output pada field `prediksi_sm10_1jam`.
2. **Klaster kondisi cuaca mikro:** K-Means dengan `RobustScaler` (`kmeans.joblib`, `scaler_kmeans.joblib`), output pada field `klaster`.
3. **Deteksi anomali pembacaan sensor:** Isolation Forest dengan `RobustScaler` (`iforest.joblib`, `scaler_iforest.joblib`), output pada field `anomali`.
4. **Kontrol kran & peringatan:** Dihitung langsung menggunakan logika ambang batas di `rules.py` (bukan dari model ML).

## Struktur Direktori

```text
sawi-flask-api/
├── app.py              
├── config.py           # Konfigurasi database, path file, dan ambang batas aturan
├── data_source.py      # Pembacaan data dari MySQL / dummy CSV serta penyimpanan status kran
├── fitur.py            # Fungsi rekayasa fitur (disamakan dengan notebook training)
├── predictor.py        # Loader dan wrapper inferensi untuk file .joblib
├── rules.py            # Logika histeresis kran air dan generator alert
├── artifacts/          # Tempat menyimpan file .joblib hasil training
├── data/               # Data contoh (feeds.csv / dummy_sensor.csv) untuk uji lokal
├── sql/schema.sql      # DDL tabel data_sensor dan status_kran di MySQL
├── requirements.txt    
└── .env.example        # Contoh variabel environment
```

## Cara Menjalankan di Lokal

1. Instalasi dependensi:
   ```bash
   pip install -r requirements.txt
   ```
2. Salin konfigurasi environment:
   ```bash
   cp .env.example .env    
   ```
3. Jalankan API:
   ```bash
   flask run --port 5001                  # lokal / development
   gunicorn -w 2 -b 0.0.0.0:5001 app:app  # server / production
   ```

Konfigurasi `.env`:
- `MODE_DATA=dummy` : memakai data simulasi di `data/` tanpa koneksi MySQL.
- `MODE_DATA=mysql` : mengambil data dari tabel `data_sensor` (jalankan `sql/schema.sql` terlebih dahulu untuk tabel `status_kran`).
- Jika `artifacts/` masih kosong, API tetap berjalan dan mengembalikan `null` pada field hasil model.

## Daftar Endpoint

- `GET /` : Status server, mode data, dan kelengkapan model yang termuat.
- `GET /api/prediksi` : Hasil pembacaan terbaru dan prediksi untuk semua node.
- `GET /api/prediksi/<node_id>` : Hasil spesifik per node (`node1` atau `node2`).

Contoh respons `GET /api/prediksi/node1`:

```json
{
  "node_id": "node1",
  "status": "ok",
  "waktu": "2026-12-11 10:20:00",
  "sensor": {
    "suhu_udara": 41.2,
    "rh_udara": 76.5,
    "lux": 48210.0,
    "suhu_tanah_10": 29.8,
    "suhu_tanah_30": 27.1,
    "sm_10": 64.3,
    "sm_30": 88.9,
    "sm_50": 95.2
  },
  "prediksi_sm10_1jam": 62.1,
  "klaster": "Siang Terik",
  "anomali": false,
  "diimputasi": false,
  "kran_on": false,
  "alerts": [
    {
      "jenis": "suhu_ekstrem",
      "tingkat": "peringatan",
      "judul": "Suhu udara terlalu tinggi",
      "pesan": "Suhu udara 41,2°C, di atas batas 40°C. Kemungkinan sensor terkena matahari langsung, cek pelindung sensor."
    },
    {
      "jenis": "kelembapan_udara_rendah",
      "tingkat": "info",
      "judul": "Udara terlalu kering",
      "pesan": "Kelembapan udara 76,5%, di bawah batas ideal 80%. Penguapan meningkat, tanaman lebih cepat kehilangan air."
    }
  ]
}
```

Jika jumlah baris data belum memenuhi kebutuhan fitur lag (minimal 7 baris), respons yang dikembalikan adalah `{"node_id": "...", "status": "data_kurang", "pesan": "..."}`.

## Logika Kontrol Kran & Peringatan

**Kontrol Kran (Histeresis pada `sm_10`):**
- Menyala (`kran_on: true`) saat `sm_10 < 60%`.
- Mati (`kran_on: false`) saat `sm_10 >= 80%`.
- Di antara `60% - 80%`, mempertahankan status terakhir yang tersimpan di tabel `status_kran`. Nilai persen sensor diasumsikan setara dengan persen kapasitas lapang.

**Daftar Peringatan (`alerts`):**
- `anomali_sensor` (`peringatan`): Isolation Forest mendeteksi bacaan sensor yang menyimpang.
- `suhu_ekstrem` (`peringatan`): Suhu udara di atas `40°C`.
- `butuh_air` (`peringatan`): Kelembapan tanah 10 cm di bawah `60%`.
- `kelembapan_udara_rendah` (`info`): RH udara di bawah `80%`.
- `kelembapan_udara_tinggi` (`info`): RH udara di atas `90%`.
- `data_terlambat` (`info`): Selisih waktu pengiriman data melebihi `15 menit` (interval normal 10 menit).

## Catatan Keterbatasan Data & Model

- Dataset latih berasal dari `node1` (8–10 Desember 2026) pada kondisi musim hujan, sehingga kelembapan tanah cenderung bertahan tinggi (86–99%).
- Suhu udara siang hari sempat tercatat di atas `50°C` akibat sensor terkena paparan matahari langsung.
- `node2` menggunakan sensor berbeda (DHT11 dan FC-28 resistif) serta hanya memiliki 1 sensor suhu tanah (10 cm). Kekosongan suhu tanah 30 cm diisi menggunakan median data latih (`diimputasi: true`), sehingga akurasi prediksinya lebih terbatas dibanding `node1`.