import numpy as np
import pandas as pd

# fitur disamakan dengan notebook training

ALIAS_NOTEBOOK = {
    "suhu_udara": "ta",
    "rh_udara": "rh",
    "suhu_tanah_10": "ts10",
    "suhu_tanah_30": "ts30",
    "sm_10": "sm10",
    "sm_30": "sm30",
    "sm_50": "sm50",
}

def buat_fitur(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for asli, alias in ALIAS_NOTEBOOK.items():
        df[alias] = df[asli]

    # K-Means & Isolation Forest: ta, rh, lux_log
    df["lux_log"] = np.log1p(df["lux"].clip(lower=0))

    # Random Forest (prediksi perubahan sm10 1 jam ke depan)
    df["sm10_lag1"] = df["sm10"].shift(1)
    df["sm10_lag3"] = df["sm10"].shift(3)
    df["sm10_lag6"] = df["sm10"].shift(6)
    df["delta_1jam"] = df["sm10"] - df["sm10"].shift(6)
    jam = df["waktu"].dt.hour + df["waktu"].dt.minute / 60
    df["jam_sin"] = np.sin(2 * np.pi * jam / 24)
    df["jam_cos"] = np.cos(2 * np.pi * jam / 24)
    return df

def isi_selisih_suhu_tanah(df: pd.DataFrame, median: float) -> pd.DataFrame:
    df = df.copy()
    df["selisih_suhu_tanah"] = df["suhu_tanah_10"] - df["suhu_tanah_30"]
    kosong = df["selisih_suhu_tanah"].isna()
    df.loc[kosong, "selisih_suhu_tanah"] = median
    df["diimputasi"] = kosong
    return df