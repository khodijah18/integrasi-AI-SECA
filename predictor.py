import os
import joblib
import pandas as pd
import config


def _muat_file(nama_file: str):
    path = os.path.join(config.FOLDER_ARTIFACTS, nama_file)
    return joblib.load(path) if os.path.exists(path) else None


class Predictor:
    def __init__(self):
        self.model_sm10 = _muat_file("model_sm10.joblib")
        self.kmeans = _muat_file("kmeans.joblib")
        self.scaler_kmeans = _muat_file("scaler_kmeans.joblib")
        self.iforest = _muat_file("iforest.joblib")
        self.scaler_iforest = _muat_file("scaler_iforest.joblib")

    def status(self) -> dict:
        return {k: v is not None for k, v in vars(self).items()}

    @staticmethod
    def _ambil_fitur(obj, cadangan: list) -> list:
        return list(getattr(obj, "feature_names_in_", cadangan))

    @staticmethod
    def _scale(scaler, X):
        return scaler.transform(X) if scaler is not None else X

    def prediksi_sm10(self, baris: pd.DataFrame):
        if self.model_sm10 is None:
            return None
        kolom = self._ambil_fitur(self.model_sm10, config.FITUR_SM10_CADANGAN)
        X = baris[kolom]
        if X.isna().any(axis=None):
            return None
        delta = float(self.model_sm10.predict(X)[0])
        return round(float(baris["sm10"].iloc[0]) + delta, 2)

    def klaster(self, baris: pd.DataFrame):
        if self.kmeans is None:
            return None
        kolom = self._ambil_fitur(self.scaler_kmeans, config.FITUR_KMEANS)
        X = self._scale(self.scaler_kmeans, baris[kolom])
        idx = int(self.kmeans.predict(X)[0])
        return config.NAMA_KLASTER.get(idx, f"Klaster {idx}")

    def anomali(self, baris: pd.DataFrame):
        if self.iforest is None:
            return None
        acuan = self.scaler_iforest if self.scaler_iforest is not None else self.iforest
        kolom = self._ambil_fitur(acuan, config.FITUR_IFOREST_CADANGAN)
        X = self._scale(self.scaler_iforest, baris[kolom])
        return bool(self.iforest.predict(X)[0] == -1)