Proyek mata kuliah **Sistem Elektronika Cerdas Agroindustri**: pemantauan iklim mikro dan kondisi tanah tanaman sawi berbasis IoT multi-node dan AI (data tabular).

API ini membaca data sensor dari MySQL, menghitung fitur, menjalankan model AI, menerapkan aturan kran dan peringatan, lalu mengirim hasilnya sebagai JSON untuk website.

Asumsi tanaman sementara = sawi

## Alur Kerja

```text
ESP32 (node1, node2) -> ThingSpeak / MQTT -> MySQL -> Flask API (Cloud Panel) -> JSON -> Website
```

Model yang dipakai bersifat statis (dilatih terpisah di Google Colab), tidak ada retraining otomatis.

## Komponen AI

| Komponen | Metode | Fitur input | Output di JSON |
|---|---|---|---|
| Prediksi kelembapan tanah 10 cm, 1 jam ke depan | Random Forest (memprediksi perubahan `sm_10`) | kelembapan tanah 10/30/50 cm, suhu tanah 10 cm, cahaya, riwayat `sm_10` 1 jam terakhir, jam | `prediksi_sm10_1jam` |
| Pengelompokan kondisi cuaca mikro | K-Means (k=3) + StandardScaler | suhu udara, kelembapan udara, log cahaya | `klaster` |
| Deteksi bacaan sensor tidak wajar | Isolation Forest + StandardScaler | suhu udara, kelembapan udara, log cahaya | `anomali` |

Hasil evaluasi prediksi (data uji): MAE Random Forest **0,579** vs baseline persistence (nilai sekarang dianggap sama 1 jam lagi) **0,689**.

Nama klaster: `Malam Lembap`, `Pagi-Sore`, `Siang Terik`.

Data Open-Meteo dipakai di notebook sebagai pembanding cuaca (bukti sensor kepanasan), bukan sebagai input model, agar API cukup memakai data sensor dari database.

Kontrol kran dan peringatan adalah **aturan biasa** (bukan model), ada di `rules.py`.

## Struktur Direktori

```
├── app.py           # endpoint Flask
├── config.py        # pengaturan & ambang batas
├── data_source.py   # ambil data (MySQL / dummy) + simpan status kran
├── fitur.py         # pembuat fitur (disalin dari notebook training)
├── predictor.py     # memuat & menjalankan model
├── rules.py         # aturan kran histeresis & alert
├── artifacts/       # file hasil training
├── data/            # data dummy untuk testing
├── sql/schema.sql   # skema tabel MySQL
├── requirements.txt
└── .env.example
```


## Cara Menjalankan di Lokal

   ```bash
   pip install -r requirements.txt
   cp .env.example .env    # atur MODE_DATA dan koneksi MySQL
   python app.py               # lokal / development
   gunicorn -w 2 -b 0.0.0.0:5001 app:app  # server / production
   ```

### Konfigurasi `.env`

| Variabel | Isi |
|---|---|
| `MODE_DATA` | `dummy` (data simulasi di `data/`, tanpa MySQL) atau `mysql` |
| `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DB` | Koneksi database |
| `TABEL_SENSOR` | Nama tabel data sensor |
| `SIMPAN_KRAN` | `file` (status kran di `data/status_kran.json`) atau `mysql` (tabel `status_kran`, jalankan `sql/schema.sql` dulu) |

Jika nama kolom di tabel MySQL berbeda dengan nama di API, cukup ubah bagian kanan `PETA_KOLOM_MYSQL` di `config.py`.

## Endpoint
| Method | URL | Keterangan |
|---|---|---|
| GET | `/` | Cek status API dan artefak yang termuat |
| GET | `/api/prediksi` | Hasil semua node |
| GET | `/api/prediksi/<node_id>` | Hasil satu node (`node1` / `node2`) |

### Contoh respons `/api/prediksi/node1`

```json
{
  "node_id": "node1",
  "status": "ok",
  "waktu": "2026-12-11 10:20:00",
  "sensor": {
    "suhu_udara": 41.2, "rh_udara": 76.5, "lux": 48210.0,
    "suhu_tanah_10": 29.8, "suhu_tanah_30": 27.1,
    "sm_10": 64.3, "sm_30": 88.9, "sm_50": 95.2
  },
  "prediksi_sm10_1jam": 62.1,
  "klaster": "Siang Terik",
  "anomali": false,
  "kran_on": false,
  "alerts": [
    {"jenis": "suhu_ekstrem", "tingkat": "peringatan", "judul": "Suhu udara terlalu tinggi",
     "pesan": "Suhu udara 41,2°C, di atas batas 40°C. Kemungkinan sensor terkena matahari langsung, cek pelindung sensor."},
    {"jenis": "kelembapan_udara_rendah", "tingkat": "info", "judul": "Udara terlalu kering",
     "pesan": "Kelembapan udara 76,5%, di bawah batas ideal 80%. Penguapan meningkat, tanaman lebih cepat kehilangan air."}
  ]
}
```

Jika riwayat data belum cukup (minimal 7 data terakhir per node): `{"node_id": "...", "status": "data_kurang", "pesan": "..."}`.

### Arti field

| Field | Arti |
|---|---|
| `waktu` | Waktu data sensor terakhir (WIB) |
| `sensor` | Nilai sensor terakhir apa adanya |
| `prediksi_sm10_1jam` | Perkiraan kelembapan tanah 10 cm satu jam lagi (%) |
| `klaster` | Kondisi cuaca mikro saat ini |
| `anomali` | `true` jika bacaan sensor menyimpang dari pola normal |
| `kran_on` | Status kran otomatis |
| `alerts[].tingkat` | `peringatan` (perlu perhatian) atau `info` |
| `alerts[].judul` | Judul singkat untuk ditampilkan di website |
| `alerts[].pesan` | Penjelasan: nilai, batas, dan saran tindakan |

## Aturan kran (histeresis)

- Nyala jika `sm_10 < 60%`
- Mati jika `sm_10 ≥ 80%`
- Di antara 60–80%: status sebelumnya dipertahankan (disimpan di file atau tabel `status_kran`, sesuai `SIMPAN_KRAN`)

Asumsi: persen sensor setara persen kapasitas lapang (belum dikalibrasi).

## Aturan peringatan

| Jenis | Kondisi | Tingkat |
|---|---|---|
| `anomali_sensor` | Isolation Forest mendeteksi anomali | peringatan |
| `suhu_ekstrem` | Suhu udara > 40°C | peringatan |
| `butuh_air` | `sm_10` < 60% | peringatan |
| `kelembapan_udara_rendah` | Kelembapan udara < 80% | info |
| `kelembapan_udara_tinggi` | Kelembapan udara > 90% | info |
| `data_terlambat` | Jeda data > 15 menit (antar-baris atau sejak data terakhir) | info |

## Keterbatasan

- Model dilatih dari data node1 (8–10 Des 2026, ±3 hari) saat musim hujan. Kelembapan tanah 10 cm di data latih hanya 90–96%, sehingga prediksi saat tanah kering (sekitar batas 60%) belum teruji.
- Suhu siang di data latih sempat > 50°C, diduga sensor terpapar matahari langsung tanpa pelindung.
- node2 memakai sensor berbeda (DHT11, FC-28 resistif) dan belum ada data riilnya, sehingga hasil model untuk node2 belum tervalidasi. Pastikan output kelembapan tanah FC-28 sudah dalam persen (0–100).
