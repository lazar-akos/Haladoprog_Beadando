"""
Gépi tanulási és modell-összehasonlító modul a Lakásár-becslő rendszerhez.

Kizárólag a két engedélyezett scikit-learn regressziós modellt valósítja meg:
1. Lineáris Regresszió (`sklearn.linear_model.LinearRegression`)
2. Random Forest Regresszió (`sklearn.ensemble.RandomForestRegressor`)

Elvégzi a kategorikus változók One-Hot kódolását (`pd.get_dummies`), a 80%-20%
tanító-teszt felosztást (`random_state=42`), a modellek betanítását, az MSE,
RMSE, MAE, Tanító R² és Teszt R² metrikák kiszámítását, a fontos tényezők
(Feature Importance és együtthatók) kinyerését, valamint az egyedi lakások
árbecslését.

Készítették: Lázár Ákos (EUVG2G) és Kovács Balázs (LVA07D)
"""

from typing import Any
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split


class IngatlanModellezo:
    """
    A Lineáris Regresszió és a Random Forest Regresszió tanítását,
    kiértékelését és előrejelzését összefogó osztály.
    """

    JELLEMZO_MAGYAR_NEVEK = {
        "alapterulet_nm": "Alapterület (m²)",
        "szobaszam": "Szobaszám",
        "emelet": "Emelet",
        "epitesi_ev": "Építési év",
        "erkely": "Erkély (van/nincs)",
        "lift": "Lift (van/nincs)",
        "allapot_Atlagos": "Állapot: Átlagos",
        "allapot_Felujitando": "Állapot: Felújítandó",
        "allapot_Jo": "Állapot: Jó",
        "allapot_Ujszeru": "Állapot: Újszerű",
        "futes_Elektromos": "Fűtés: Elektromos",
        "futes_Gazcirko": "Fűtés: Gázcirkó",
        "futes_Hoszivattyu": "Fűtés: Hőszivattyú",
        "futes_Tavfutes": "Fűtés: Távfűtés",
        "elhelyezkedes_Agglomeracio": "Hely: Agglomeráció",
        "elhelyezkedes_Belvaros": "Hely: Belváros",
        "elhelyezkedes_Kulvaros": "Hely: Külváros",
        "elhelyezkedes_Zoldovezet": "Hely: Zöldövezet",
    }

    def __init__(self, random_state: int = 42) -> None:
        """Inicializálja a modellezőt a két engedélyezett regressziós modellel."""
        self.random_state = random_state
        self.linearis_model = LinearRegression()
        self.random_forest_model = RandomForestRegressor(
            n_estimators=100,
            random_state=self.random_state,
        )
        self.kodolt_oszlopok: list[str] = []
        self.metrikak: dict[str, dict[str, Any]] = {}
        self.teszt_adatok: dict[str, np.ndarray] = {}
        self.fontos_tenyezok: dict[str, Any] = {}
        self.jobb_model_kulcs: str = "random_forest"
        self.jobb_model_nev: str = "Random Forest Regresszió"

    def _jellemzok_kodolasa(
        self, bemeneti_df: pd.DataFrame, tanulasi_fazis: bool = False
    ) -> pd.DataFrame:
        """
        Előállítja a One-Hot kódolt jellemzőmátrixot (`pd.get_dummies`),
        és garantálja, hogy egyedi lakás becslésekor pontosan ugyanazok
        az oszlopok és sorrend álljanak elő, mint tanításkor.
        """
        kategorikus_oszlopok = ["allapot", "futes", "elhelyezkedes"]
        kodolt_df = pd.get_dummies(
            bemeneti_df,
            columns=kategorikus_oszlopok,
            dtype=float,
        )

        if tanulasi_fazis:
            self.kodolt_oszlopok = list(kodolt_df.columns)
            return kodolt_df

        # Előrejelzéskor a hiányzó dummy oszlopokat 0.0-val pótoljuk és sorba rendezzük
        utolagos_df = kodolt_df.reindex(columns=self.kodolt_oszlopok, fill_value=0.0)
        return utolagos_df

    @staticmethod
    def _modell_metrikak_szamitasa(
        y_tanito_valos: np.ndarray,
        y_tanito_becsult: np.ndarray,
        y_teszt_valos: np.ndarray,
        y_teszt_becsult: np.ndarray,
    ) -> dict[str, float]:
        """Kiszámítja az MSE, RMSE, MAE, Teszt R² és Tanító R² metrikákat."""
        mse_ertek = float(mean_squared_error(y_teszt_valos, y_teszt_becsult))
        rmse_ertek = float(np.sqrt(mse_ertek))
        mae_ertek = float(mean_absolute_error(y_teszt_valos, y_teszt_becsult))
        teszt_r2 = float(r2_score(y_teszt_valos, y_teszt_becsult))
        tanito_r2 = float(r2_score(y_tanito_valos, y_tanito_becsult))

        return {
            "mse": mse_ertek,
            "rmse": rmse_ertek,
            "mae": mae_ertek,
            "teszt_r2": teszt_r2,
            "tanito_r2": tanito_r2,
            "r2_kulonbseg": float(tanito_r2 - teszt_r2),
        }

    def modellek_tanitasa_es_kiertekelese(self, tisztitott_df: pd.DataFrame) -> dict[str, Any]:
        """
        Felosztja a tisztított adathalmazt 80% tanító és 20% teszt részre,
        betanítja a Lineáris Regresszió és a Random Forest Regresszió modelleket,
        és kiszámítja az összes kiértékelési metrikát és a fontos tényezőket.
        """
        jellemzo_oszlopok = [col for col in tisztitott_df.columns if col != "ar_ft"]
        x_nyers = tisztitott_df[jellemzo_oszlopok].copy()
        y_valos = tisztitott_df["ar_ft"].to_numpy(dtype=float)

        x_kodolt = self._jellemzok_kodolasa(x_nyers, tanulasi_fazis=True)

        x_tanito, x_teszt, y_tanito, y_teszt = train_test_split(
            x_kodolt,
            y_valos,
            test_size=0.20,
            random_state=self.random_state,
        )

        # 1. Modell: Lineáris Regresszió
        self.linearis_model = LinearRegression()
        self.linearis_model.fit(x_tanito, y_tanito)
        lin_tanito_pred = self.linearis_model.predict(x_tanito)
        lin_teszt_pred = self.linearis_model.predict(x_teszt)

        # 2. Modell: Random Forest Regresszió
        self.random_forest_model = RandomForestRegressor(
            n_estimators=100,
            random_state=self.random_state,
        )
        self.random_forest_model.fit(x_tanito, y_tanito)
        rf_tanito_pred = self.random_forest_model.predict(x_tanito)
        rf_teszt_pred = self.random_forest_model.predict(x_teszt)

        lin_metrikak = self._modell_metrikak_szamitasa(
            y_tanito, lin_tanito_pred, y_teszt, lin_teszt_pred
        )
        rf_metrikak = self._modell_metrikak_szamitasa(
            y_tanito, rf_tanito_pred, y_teszt, rf_teszt_pred
        )

        if rf_metrikak["teszt_r2"] >= lin_metrikak["teszt_r2"]:
            self.jobb_model_kulcs = "random_forest"
            self.jobb_model_nev = "Random Forest Regresszió"
        else:
            self.jobb_model_kulcs = "linearis_regresszio"
            self.jobb_model_nev = "Lineáris Regresszió"

        self.metrikak = {
            "linearis_regresszio": {
                "nev": "Lineáris Regresszió",
                **lin_metrikak,
                "legjobb": self.jobb_model_kulcs == "linearis_regresszio",
            },
            "random_forest": {
                "nev": "Random Forest Regresszió",
                **rf_metrikak,
                "legjobb": self.jobb_model_kulcs == "random_forest",
            },
            "tanito_elemszam": int(len(x_tanito)),
            "teszt_elemszam": int(len(x_teszt)),
            "jobb_model_kulcs": self.jobb_model_kulcs,
            "jobb_model_nev": self.jobb_model_nev,
        }

        self.teszt_adatok = {
            "y_teszt_valos": y_teszt,
            "lin_teszt_becsult": lin_teszt_pred,
            "rf_teszt_becsult": rf_teszt_pred,
        }

        self.fontos_tenyezok = self._fontos_tenyezok_kinyerese()
        return self.metrikak

    def _fontos_tenyezok_kinyerese(self) -> dict[str, Any]:
        """
        Kinyeri és sorba rendezi a Random Forest `feature_importances_` értékeit
        és a Lineáris Regresszió `coef_` együtthatóit magyar nyelvű címkékkel.
        """
        rf_sulyok = self.random_forest_model.feature_importances_
        lin_egyutthatok = self.linearis_model.coef_

        rf_lista = []
        lin_lista = []

        for oszlop, rf_ertek, lin_ertek in zip(
            self.kodolt_oszlopok, rf_sulyok, lin_egyutthatok
        ):
            magyar_cimke = self.JELLEMZO_MAGYAR_NEVEK.get(oszlop, oszlop)
            rf_lista.append(
                {
                    "oszlop": oszlop,
                    "cimke": magyar_cimke,
                    "fontossag": float(rf_ertek),
                    "fontossag_szazalek": round(float(rf_ertek) * 100.0, 2),
                }
            )
            lin_lista.append(
                {
                    "oszlop": oszlop,
                    "cimke": magyar_cimke,
                    "egyutthato_ft": float(lin_ertek),
                    "egyutthato_millio_ft": round(float(lin_ertek) / 1_000_000.0, 3),
                }
            )

        rf_rendezett = sorted(rf_lista, key=lambda elem: elem["fontossag"], reverse=True)
        lin_rendezett = sorted(
            lin_lista, key=lambda elem: abs(elem["egyutthato_ft"]), reverse=True
        )

        return {
            "random_forest_fontossag": rf_rendezett,
            "linearis_egyutthatok": lin_rendezett,
            "tengelymetszet_ft": float(self.linearis_model.intercept_),
        }

    def egyedi_lakas_arbecslese(self, lakas_jellemzok: dict[str, Any]) -> dict[str, Any]:
        """
        Egyetlen lakás paraméterei alapján megbecsüli a várható eladási árat
        mind a Lineáris Regresszió, mind a Random Forest Regresszió modellel.
        Visszaadja a forintban és millió forintban formázott árakat, az eltérést,
        a négyzetméterárat, valamint a teszthalmaz alapján pontosabb modellt.
        """
        bemeneti_df = pd.DataFrame([lakas_jellemzok])
        if "ar_ft" in bemeneti_df.columns:
            bemeneti_df = bemeneti_df.drop(columns=["ar_ft"])

        kodolt_bemenet = self._jellemzok_kodolasa(bemeneti_df, tanulasi_fazis=False)

        lin_ar_ft = int(round(float(self.linearis_model.predict(kodolt_bemenet)[0])))
        rf_ar_ft = int(round(float(self.random_forest_model.predict(kodolt_bemenet)[0])))

        alapterulet_nm = max(1, int(lakas_jellemzok["alapterulet_nm"]))
        lin_nm_ar_ft = int(round(lin_ar_ft / alapterulet_nm))
        rf_nm_ar_ft = int(round(rf_ar_ft / alapterulet_nm))

        elteres_ft = abs(rf_ar_ft - lin_ar_ft)
        elteres_szazalek = round((elteres_ft / max(1, lin_ar_ft)) * 100.0, 2)

        ajanlott_ar_ft = (
            rf_ar_ft if self.jobb_model_kulcs == "random_forest" else lin_ar_ft
        )

        return {
            "linearis_becsult_ar_ft": lin_ar_ft,
            "linearis_becsult_ar_millio": round(lin_ar_ft / 1_000_000.0, 2),
            "linearis_nm_ar_ft": lin_nm_ar_ft,
            "random_forest_becsult_ar_ft": rf_ar_ft,
            "random_forest_becsult_ar_millio": round(rf_ar_ft / 1_000_000.0, 2),
            "random_forest_nm_ar_ft": rf_nm_ar_ft,
            "elteres_ft": elteres_ft,
            "elteres_millio": round(elteres_ft / 1_000_000.0, 2),
            "elteres_szazalek": elteres_szazalek,
            "pontosabb_model_nev": self.jobb_model_nev,
            "pontosabb_model_kulcs": self.jobb_model_kulcs,
            "ajanlott_ar_ft": ajanlott_ar_ft,
            "ajanlott_ar_millio": round(ajanlott_ar_ft / 1_000_000.0, 2),
        }
