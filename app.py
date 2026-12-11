from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
from flask import Flask, jsonify

import config
import data_source
import rules
from fitur import buat_fitur, isi_selisih_suhu_tanah
from predictor import Predictor

app = Flask(__name__)
app.json.sort_keys = False
app.json.ensure_ascii = False
predictor = Predictor()

WIB = ZoneInfo("Asia/Jakarta")


def _sekarang_wib() -> pd.Timestamp:
    return pd.Timestamp(datetime.now(WIB).replace(tzinfo=None))


def _bulatkan(val):
    return None if pd.isna(val) else round(float(val), 2)


@app.after_request
def tambah_cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    return resp


def proses_node(node_id: str) -> dict:
    df = data_source.ambil_data_terakhir(node_id)
    if len(df) < config.MIN_BARIS_RIWAYAT:
        return {
            "node_id": node_id,
            "status": "data_kurang",
            "pesan": f"Butuh minimal {config.MIN_BARIS_RIWAYAT} baris, saat ini baru {len(df)}.",
        }

    # Hitung fitur dulu baru imputasi selisih suhu tanah agar nilai node2 tidak tertimpa NaN
    df = buat_fitur(df)
    df = isi_selisih_suhu_tanah(df, config.MEDIAN_SELISIH_SUHU_TANAH)
    terakhir = df.iloc[[-1]]
    t = terakhir.iloc[0]

    anomali = predictor.anomali(terakhir)
    kran_lama = data_source.baca_status_kran(node_id)
    kran_baru = rules.tentukan_kran(t["sm_10"], kran_lama)
    data_source.simpan_status_kran(node_id, kran_baru)

    waktu_acuan = df["waktu"].max() if config.MODE_DATA == "dummy" else _sekarang_wib()

    return {
        "node_id": node_id,
        "status": "ok",
        "waktu": t["waktu"].strftime("%Y-%m-%d %H:%M:%S"),
        "sensor": {k: _bulatkan(t[k]) for k in config.KOLOM_SENSOR[2:]},
        "prediksi_sm10_1jam": predictor.prediksi_sm10(terakhir),
        "klaster": predictor.klaster(terakhir),
        "anomali": anomali,
        "diimputasi": bool(t["diimputasi"]),
        "kran_on": kran_baru,
        "alerts": rules.buat_alerts(df, anomali, waktu_acuan, kran_baru),
    }


@app.get("/")
def cek_status():
    return jsonify({
        "status": "jalan",
        "mode_data": config.MODE_DATA,
        "artefak_dimuat": predictor.status(),
    })


@app.get("/api/prediksi")
def prediksi_semua_node():
    return jsonify({
        "waktu_server": _sekarang_wib().strftime("%Y-%m-%d %H:%M:%S"),
        "mode_data": config.MODE_DATA,
        "data": [proses_node(n) for n in config.DAFTAR_NODE],
    })


@app.get("/api/prediksi/<node_id>")
def prediksi_satu_node(node_id: str):
    if node_id not in config.DAFTAR_NODE:
        return jsonify({"error": f"node '{node_id}' tidak dikenal"}), 404
    return jsonify(proses_node(node_id))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)