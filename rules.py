import pandas as pd
import config


def tentukan_kran(sm_10: float, status_sebelumnya: bool) -> bool:
    if pd.isna(sm_10):
        return status_sebelumnya
    if sm_10 < config.BATAS_NYALA:
        return True
    if sm_10 >= config.BATAS_MATI:
        return False
    return status_sebelumnya


def _format_angka(x: float, desimal: int = 1) -> str:
    return f"{x:.{desimal}f}".replace(".", ",")


def _buat_item_alert(jenis: str, tingkat: str, judul: str, pesan: str) -> dict:
    return {"jenis": jenis, "tingkat": tingkat, "judul": judul, "pesan": pesan}


def buat_alerts(df: pd.DataFrame, anomali, waktu_acuan: pd.Timestamp,
                kran_on: bool = None) -> list:
    t = df.iloc[-1]
    alerts = []

    if anomali:
        alerts.append(_buat_item_alert(
            "anomali_sensor", "peringatan", "Bacaan sensor tidak wajar",
            "Data sensor terbaru menyimpang dari pola biasanya. "
            "Cek posisi dan kondisi sensor.",
        ))

    if t["suhu_udara"] > config.SUHU_EKSTREM:
        alerts.append(_buat_item_alert(
            "suhu_ekstrem", "peringatan", "Suhu udara terlalu tinggi",
            f"Suhu udara {_format_angka(t['suhu_udara'])}°C, di atas batas {config.SUHU_EKSTREM}°C. "
            "Kemungkinan sensor terkena matahari langsung, cek pelindung sensor.",
        ))

    if t["sm_10"] < config.BATAS_NYALA:
        aksi = " Kran air dinyalakan otomatis." if kran_on else ""
        alerts.append(_buat_item_alert(
            "butuh_air", "peringatan", "Tanah kering, perlu disiram",
            f"Kelembapan tanah (kedalaman 10 cm) {_format_angka(t['sm_10'])}%, "
            f"di bawah batas {config.BATAS_NYALA}%.{aksi}",
        ))

    rh = t["rh_udara"]
    if rh < config.RH_MIN:
        alerts.append(_buat_item_alert(
            "kelembapan_udara_rendah", "info", "Udara terlalu kering",
            f"Kelembapan udara {_format_angka(rh)}%, di bawah batas ideal {config.RH_MIN}%. "
            "Penguapan meningkat, tanaman lebih cepat kehilangan air.",
        ))
    elif rh > config.RH_MAX:
        alerts.append(_buat_item_alert(
            "kelembapan_udara_tinggi", "info", "Udara terlalu lembap",
            f"Kelembapan udara {_format_angka(rh)}%, di atas batas ideal {config.RH_MAX}%. "
            "Risiko jamur dan penyakit daun meningkat.",
        ))

    jeda_antar = df["waktu"].diff().dt.total_seconds().div(60).iloc[-1]
    jeda_sekarang = (waktu_acuan - t["waktu"]).total_seconds() / 60
    jeda = max(jeda_antar if pd.notna(jeda_antar) else 0, jeda_sekarang)
    if jeda > config.TELAT_MENIT:
        alerts.append(_buat_item_alert(
            "data_terlambat", "info", "Data sensor terlambat",
            f"Ada jeda data {jeda:.0f} menit (normalnya tiap {config.INTERVAL_MENIT} menit). "
            "Cek koneksi internet atau daya node.",
        ))

    return alerts