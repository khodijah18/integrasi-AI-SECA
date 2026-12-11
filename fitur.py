import numpy as np
import pandas as pd

# Placeholder sementara sebelum notebook training selesai.
# Nanti salin fungsi buat_fitur() dan isi_selisih_suhu_tanah() dari notebook ke sini.


def buat_fitur(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["log_lux"] = np.log1p(df["lux"].clip(lower=0))
    df["jam"] = df["waktu"].dt.hour
    for i in range(1, 7):
        df[f"sm_10_lag{i}"] = df["sm_10"].shift(i)
    return df


def isi_selisih_suhu_tanah(df: pd.DataFrame, median: float) -> pd.DataFrame:
    df = df.copy()
    df["selisih_suhu_tanah"] = df["suhu_tanah_10"] - df["suhu_tanah_30"]
    kosong = df["selisih_suhu_tanah"].isna()
    df.loc[kosong, "selisih_suhu_tanah"] = median
    df["diimputasi"] = kosong
    return df