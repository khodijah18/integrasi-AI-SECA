import os
from dotenv import load_dotenv

load_dotenv()

# ambil nilai dari .env

def _env(nama: str) -> str:
    nilai = os.getenv(nama)
    if nilai is None:
        raise RuntimeError(f"'{nama}' belum ada di file .env")
    return nilai

MODE_DATA = os.getenv("MODE_DATA")

MODE_DATA = _env("MODE_DATA")    
MYSQL = {
    "host": _env("MYSQL_HOST"),
    "port": int(_env("MYSQL_PORT")),
    "user": _env("MYSQL_USER"),
    "password": _env("MYSQL_PASSWORD"),
    "database": _env("MYSQL_DB"),
}
TABEL_SENSOR = _env("TABEL_SENSOR")
SIMPAN_KRAN = _env("SIMPAN_KRAN") 

TABEL_KRAN = "status_kran"
FILE_DUMMY = "data/dummy_sensor.csv"
FILE_STATUS_KRAN = "data/status_kran.json"

DAFTAR_NODE = ["node1", "node2"]

KOLOM_SENSOR = [
    "waktu", "node_id", "suhu_udara", "rh_udara", "lux",
    "suhu_tanah_10", "suhu_tanah_30", "sm_10", "sm_30", "sm_50",
]

# Nama kolom di MySQL. Kiri = nama di Flask (jangan diubah), kanan = nama kolom di database tim web. Jika namanya beda, cukup ubah yang kanan.
PETA_KOLOM_MYSQL = {
    "waktu": "waktu",
    "node_id": "node_id",
    "suhu_udara": "suhu_udara",
    "rh_udara": "rh_udara",
    "lux": "lux",
    "suhu_tanah_10": "suhu_tanah_10",
    "suhu_tanah_30": "suhu_tanah_30",
    "sm_10": "sm_10",
    "sm_30": "sm_30",
    "sm_50": "sm_50",
}

# Terkonfirmasi dari feeds.csv: interval pengiriman 10 menit, lag terjauh 6 baris (60 menit)
INTERVAL_MENIT = 10
MIN_BARIS_RIWAYAT = 7       
JUMLAH_BARIS_DITARIK = 12 

FOLDER_ARTIFACTS = "artifacts"

# Dari notebook (rata-rata per klaster) = 0: 26,6°C lux ~0  | 1: 50,2°C lux tertinggi | 2: 31,3°C

NAMA_KLASTER = {0: "Malam Lembap", 2: "Pagi-Sore", 1: "Siang Terik"}  # sesuaikan dengan catatan model
FITUR_KMEANS = ["ta", "rh", "lux_log"]
FITUR_SM10_CADANGAN = ["sm10", "sm30", "sm50", "ts10", "lux_log",
                       "sm10_lag1", "sm10_lag3", "sm10_lag6",
                       "delta_1jam", "jam_sin", "jam_cos"]
FITUR_IFOREST_CADANGAN = ["ta", "rh", "lux_log"]

BATAS_NYALA = 60
BATAS_MATI = 80
SUHU_EKSTREM = 40
RH_MIN = 80
RH_MAX = 90
TELAT_MENIT = 15