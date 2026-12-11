import json
import os
import numpy as np
import pandas as pd
import config


def ambil_data_terakhir(node_id: str, n: int = config.JUMLAH_BARIS_DITARIK) -> pd.DataFrame:
    if config.MODE_DATA == "mysql":
        df = _ambil_mysql(node_id, n)
    else:
        df = _ambil_dummy(node_id, n)

    if df.empty:
        return df

    df["waktu"] = pd.to_datetime(df["waktu"])
    return df.sort_values("waktu").reset_index(drop=True)


def _koneksi():
    import pymysql
    return pymysql.connect(**config.MYSQL, cursorclass=pymysql.cursors.DictCursor)


def _ambil_mysql(node_id: str, n: int) -> pd.DataFrame:
    kolom = ", ".join(config.KOLOM_SENSOR)
    query = (
        f"SELECT {kolom} FROM {config.TABEL_SENSOR} "
        f"WHERE node_id = %s ORDER BY waktu DESC LIMIT %s"
    )
    with _koneksi() as conn, conn.cursor() as cur:
        cur.execute(query, (node_id, n))
        return pd.DataFrame(cur.fetchall(), columns=config.KOLOM_SENSOR)


def _ambil_dummy(node_id: str, n: int) -> pd.DataFrame:
    if not os.path.exists(config.FILE_DUMMY):
        buat_data_dummy()
    df = pd.read_csv(config.FILE_DUMMY)
    return df[df["node_id"] == node_id].tail(n)


def buat_data_dummy(jumlah: int = 50):
    rng = np.random.default_rng(42)
    waktu = pd.date_range(
        end=pd.Timestamp.now().floor("min"),
        periods=jumlah,
        freq=f"{config.INTERVAL_MENIT}min",
    )

    hasil = []
    for node in config.DAFTAR_NODE:
        jam = waktu.hour + waktu.minute / 60
        siang = np.clip(np.sin((jam - 6) / 12 * np.pi), 0, None)
        df = pd.DataFrame({
            "waktu": waktu.strftime("%Y-%m-%d %H:%M:%S"),
            "node_id": node,
            "suhu_udara": 25 + 20 * siang + rng.normal(0, 1, jumlah),
            "rh_udara": 95 - 30 * siang + rng.normal(0, 2, jumlah),
            "lux": 50000 * siang + rng.uniform(0, 100, jumlah),
            "suhu_tanah_10": 26 + 5 * siang + rng.normal(0, 0.3, jumlah),
            "suhu_tanah_30": 26 + 2 * siang + rng.normal(0, 0.2, jumlah),
            "sm_10": np.linspace(85, 58, jumlah) + rng.normal(0, 1, jumlah),
            "sm_30": 90 + rng.normal(0, 1, jumlah),
            "sm_50": 95 + rng.normal(0, 1, jumlah),
        })
        # node2 cuma punya 1 sensor suhu tanah (10 cm)
        if node == "node2":
            df["suhu_tanah_30"] = np.nan
        hasil.append(df.round(2))

    os.makedirs(os.path.dirname(config.FILE_DUMMY), exist_ok=True)
    pd.concat(hasil).to_csv(config.FILE_DUMMY, index=False)


def baca_status_kran(node_id: str) -> bool:
    if config.MODE_DATA == "mysql":
        with _koneksi() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT kran_on FROM {config.TABEL_KRAN} WHERE node_id = %s", (node_id,))
            row = cur.fetchone()
            return bool(row["kran_on"]) if row else False

    if os.path.exists(config.FILE_STATUS_KRAN):
        with open(config.FILE_STATUS_KRAN, encoding="utf-8") as f:
            return bool(json.load(f).get(node_id, False))
    return False


def simpan_status_kran(node_id: str, kran_on: bool):
    if config.MODE_DATA == "mysql":
        with _koneksi() as conn, conn.cursor() as cur:
            cur.execute(
                f"INSERT INTO {config.TABEL_KRAN} (node_id, kran_on) VALUES (%s, %s) "
                f"ON DUPLICATE KEY UPDATE kran_on = VALUES(kran_on)",
                (node_id, int(kran_on)),
            )
            conn.commit()
        return

    status = {}
    if os.path.exists(config.FILE_STATUS_KRAN):
        with open(config.FILE_STATUS_KRAN, encoding="utf-8") as f:
            status = json.load(f)
    status[node_id] = bool(kran_on)
    os.makedirs(os.path.dirname(config.FILE_STATUS_KRAN), exist_ok=True)
    with open(config.FILE_STATUS_KRAN, "w", encoding="utf-8") as f:
        json.dump(status, f, indent=2)