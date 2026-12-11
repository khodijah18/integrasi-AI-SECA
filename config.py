import os
from dotenv import load_dotenv

load_dotenv()

MODE_DATA = os.getenv("MODE_DATA", "dummy")  # "dummy" atau "mysql"

MYSQL = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "port": int(os.getenv("MYSQL_PORT", 3306)),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "database": os.getenv("MYSQL_DB", "sawi_iot"),
}
TABEL_SENSOR = os.getenv("TABEL_SENSOR", "data_sensor")
TABEL_KRAN = os.getenv("TABEL_KRAN", "status_kran")

FILE_DUMMY = os.getenv("FILE_DUMMY", "data/dummy_sensor.csv")
FILE_STATUS_KRAN = os.getenv("FILE_STATUS_KRAN", "data/status_kran.json")

DAFTAR_NODE = ["node1", "node2"]

KOLOM_SENSOR = [
    "waktu", "node_id", "suhu_udara", "rh_udara", "lux",
    "suhu_tanah_10", "suhu_tanah_30", "sm_10", "sm_30", "sm_50",
]

# Terkonfirmasi dari data/feeds.csv: interval pengiriman 10 menit
INTERVAL_MENIT = 10
MIN_BARIS_RIWAYAT = 7       # sesuaikan jika lag/rolling terjauh di notebook > 6 baris
JUMLAH_BARIS_DITARIK = 12   # ambil lebih dari minimum sebagai buffer

FOLDER_ARTIFACTS = "artifacts"
MEDIAN_SELISIH_SUHU_TANAH = -0.56  # sesuaikan dengan median data latih di notebook
NAMA_KLASTER = {0: "Malam Lembap", 1: "Pagi-Sore", 2: "Siang Terik"}  # sesuaikan dengan catatan model
FITUR_KMEANS = ["suhu_udara", "rh_udara", "log_lux", "selisih_suhu_tanah"]
FITUR_SM10_CADANGAN = []
FITUR_IFOREST_CADANGAN = []

BATAS_NYALA = 60
BATAS_MATI = 80
SUHU_EKSTREM = 40
RH_MIN = 80
RH_MAX = 90
TELAT_MENIT = 15