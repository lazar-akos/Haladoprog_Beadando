"""
Mintaadat-generáló modul a Lakásár-becslő rendszerhez.

Ez a szkript létrehozza a `data/ingatlanok.csv` (és a visszaállításhoz használt
beépített alapértelmezett) magyar nyelvű, forint alapú adatállományt.
A generált adathalmaz legalább 260 rekordot tartalmaz, amelyben szándékosan
előfordulnak hiányzó értékek (~5-8%), duplikált sorok, valamint a megengedett
tartományon kívüli (érvénytelen és kiugró) értékek az adattisztítási pipeline
bemutatásához.

Készítették: Lázár Ákos (EUVG2G) és Kovács Balázs (LVA07D)
"""

import os
from pathlib import Path
import numpy as np
import pandas as pd


class MintaAdatGenerator:
    """Reális magyarországi lakáspiaci mintaadatokat előállító osztály."""

    def __init__(self, random_seed: int = 42) -> None:
        """Inicializálja a generátort fix véletlenszám-maggal a reprodukálhatóságért."""
        self.random_seed = random_seed
        self.rng = np.random.default_rng(self.random_seed)

        self.allapot_kategoriak = ["Felujitando", "Atlagos", "Jo", "Ujszeru"]
        self.futes_kategoriak = ["Tavfutes", "Gazcirko", "Elektromos", "Hoszivattyu"]
        self.elhelyezkedes_kategoriak = ["Belvaros", "Zoldovezet", "Kulvaros", "Agglomeracio"]

    def _egyedi_lakas_generalasa(self) -> dict:
        """Létrehoz egyetlen reális, érvényes tartományba eső lakásrekordot."""
        # Érvényes tartományok:
        # alapterulet_nm: 33 - 250 m2
        # szobaszam: 1 - 6
        # emelet: 0 - 3
        # epitesi_ev: 1965 - 2026
        # ar_ft: 20 000 000 - 100 000 000 Ft

        alapterulet_nm = int(np.clip(self.rng.normal(loc=68, scale=26), 34, 155))

        # Szobaszám arányosan az alapterülettel (1 és 6 között)
        alap_szoba = int(round(alapterulet_nm / 24.0))
        szoba_elteres = int(self.rng.choice([-1, 0, 0, 1]))
        szobaszam = int(np.clip(alap_szoba + szoba_elteres, 1, 6))

        emelet = int(self.rng.integers(0, 4))  # 0..3
        epitesi_ev = int(self.rng.integers(1965, 2027))  # 1965..2026

        # Újabb építésű lakásoknál nagyobb eséllyel jó/újszerű állapot és modern fűtés
        if epitesi_ev >= 2012:
            allapot = str(self.rng.choice(self.allapot_kategoriak, p=[0.03, 0.12, 0.40, 0.45]))
            futes = str(self.rng.choice(self.futes_kategoriak, p=[0.10, 0.35, 0.20, 0.35]))
        elif epitesi_ev >= 1990:
            allapot = str(self.rng.choice(self.allapot_kategoriak, p=[0.10, 0.30, 0.42, 0.18]))
            futes = str(self.rng.choice(self.futes_kategoriak, p=[0.20, 0.52, 0.18, 0.10]))
        else:
            allapot = str(self.rng.choice(self.allapot_kategoriak, p=[0.24, 0.38, 0.28, 0.10]))
            futes = str(self.rng.choice(self.futes_kategoriak, p=[0.42, 0.40, 0.13, 0.05]))

        elhelyezkedes = str(
            self.rng.choice(self.elhelyezkedes_kategoriak, p=[0.28, 0.27, 0.25, 0.20])
        )
        erkely = int(self.rng.choice([0, 1], p=[0.35, 0.65]))
        lift = int(self.rng.choice([0, 1], p=[0.45, 0.55]))

        # Reális árképzési képlet (Ft-ban), hogy mindkét regressziós modell jól tanulhasson
        alap_ar_ft = 13_500_000
        nm_ar_ft = 490_000 * alapterulet_nm
        szoba_felar_ft = 1_650_000 * szobaszam
        ev_hatas_ft = (epitesi_ev - 1965) * 145_000
        emelet_hatas_ft = emelet * 550_000

        allapot_szorzo_map = {
            "Felujitando": -6_500_000,
            "Atlagos": 0,
            "Jo": 4_800_000,
            "Ujszeru": 9_500_000,
        }
        futes_szorzo_map = {
            "Tavfutes": -1_800_000,
            "Elektromos": 400_000,
            "Gazcirko": 1_800_000,
            "Hoszivattyu": 5_200_000,
        }
        hely_szorzo_map = {
            "Agglomeracio": -4_500_000,
            "Kulvaros": -2_200_000,
            "Zoldovezet": 5_400_000,
            "Belvaros": 7_800_000,
        }

        extra_hatas_ft = (
            allapot_szorzo_map[allapot]
            + futes_szorzo_map[futes]
            + hely_szorzo_map[elhelyezkedes]
            + (2_100_000 if erkely == 1 else 0)
            + (1_900_000 if lift == 1 else 0)
        )

        zaj_ft = int(self.rng.normal(0, 2_200_000))
        nyers_ar_ft = (
            alap_ar_ft
            + nm_ar_ft
            + szoba_felar_ft
            + ev_hatas_ft
            + emelet_hatas_ft
            + extra_hatas_ft
            + zaj_ft
        )

        # Kerekítés 100 000 Ft-ra és korlátozás a 21M - 98M Ft tartományba
        ar_ft = int(np.clip(round(nyers_ar_ft / 100_000) * 100_000, 21_500_000, 97_500_000))

        return {
            "alapterulet_nm": alapterulet_nm,
            "szobaszam": szobaszam,
            "emelet": emelet,
            "epitesi_ev": epitesi_ev,
            "allapot": allapot,
            "futes": futes,
            "elhelyezkedes": elhelyezkedes,
            "erkely": erkely,
            "lift": lift,
            "ar_ft": ar_ft,
        }

    def adatallomany_letrehozasa(self, tiszta_sorok_szama: int = 245) -> pd.DataFrame:
        """
        Legenerálja a teljes minta DataFrame-et tiszta sorokkal, duplikátumokkal,
        hiányzó értékekkel (NaN) és szándékosan hibás/kiugró rekordokkal.
        """
        rekordok = [self._egyedi_lakas_generalasa() for _ in range(tiszta_sorok_szama)]
        lakas_df = pd.DataFrame(rekordok)

        # 1. Szándékos hiányzó értékek (~6%) elhelyezése különböző oszlopokban
        hianyzo_beallitasok = [
            ("alapterulet_nm", [4, 19, 37, 88, 129, 174]),
            ("szobaszam", [8, 44, 93, 145, 202]),
            ("emelet", [12, 63, 118, 189]),
            ("epitesi_ev", [22, 71, 134, 195, 221]),
            ("allapot", [15, 52, 104, 160, 211]),
            ("futes", [29, 81, 149, 207]),
            ("elhelyezkedes", [33, 97, 166, 230]),
            ("ar_ft", [58, 139, 218]),  # Hiányzó célváltozó -> tisztításkor eldobandó
        ]
        for oszlop, index_lista in hianyzo_beallitasok:
            for idx in index_lista:
                if idx < len(lakas_df):
                    lakas_df.loc[idx, oszlop] = np.nan

        # 2. Szándékosan érvénytelen / tartományon kívüli és kiugró rekordok
        # (Hogy a tisztítási modul mind az érvényességi határokat, mind az IQR szűrést bemutassa)
        hibas_es_kiugro_rekordok = pd.DataFrame(
            [
                # Érvénytelen: negatív ár
                {
                    "alapterulet_nm": 65,
                    "szobaszam": 3,
                    "emelet": 1,
                    "epitesi_ev": 2005,
                    "allapot": "Jo",
                    "futes": "Gazcirko",
                    "elhelyezkedes": "Zoldovezet",
                    "erkely": 1,
                    "lift": 1,
                    "ar_ft": -35_000_000,
                },
                # Érvénytelen: 0 m2 alapterület
                {
                    "alapterulet_nm": 0,
                    "szobaszam": 2,
                    "emelet": 2,
                    "epitesi_ev": 1998,
                    "allapot": "Atlagos",
                    "futes": "Tavfutes",
                    "elhelyezkedes": "Kulvaros",
                    "erkely": 0,
                    "lift": 0,
                    "ar_ft": 42_000_000,
                },
                # Érvénytelen: túl kicsi alapterület (< 33 m2)
                {
                    "alapterulet_nm": 18,
                    "szobaszam": 1,
                    "emelet": 0,
                    "epitesi_ev": 1980,
                    "allapot": "Felujitando",
                    "futes": "Elektromos",
                    "elhelyezkedes": "Belvaros",
                    "erkely": 0,
                    "lift": 0,
                    "ar_ft": 28_000_000,
                },
                # Érvénytelen: túl magas emelet (> 3)
                {
                    "alapterulet_nm": 54,
                    "szobaszam": 2,
                    "emelet": 9,
                    "epitesi_ev": 1978,
                    "allapot": "Atlagos",
                    "futes": "Tavfutes",
                    "elhelyezkedes": "Kulvaros",
                    "erkely": 1,
                    "lift": 1,
                    "ar_ft": 44_000_000,
                },
                # Érvénytelen: építési év 1965 előtti
                {
                    "alapterulet_nm": 72,
                    "szobaszam": 3,
                    "emelet": 2,
                    "epitesi_ev": 1932,
                    "allapot": "Jo",
                    "futes": "Gazcirko",
                    "elhelyezkedes": "Belvaros",
                    "erkely": 1,
                    "lift": 1,
                    "ar_ft": 59_000_000,
                },
                # Érvénytelen: ár 100 000 000 Ft felett
                {
                    "alapterulet_nm": 120,
                    "szobaszam": 5,
                    "emelet": 3,
                    "epitesi_ev": 2024,
                    "allapot": "Ujszeru",
                    "futes": "Hoszivattyu",
                    "elhelyezkedes": "Zoldovezet",
                    "erkely": 1,
                    "lift": 1,
                    "ar_ft": 185_000_000,
                },
                # Érvénytelen: ár 20 000 000 Ft alatt
                {
                    "alapterulet_nm": 45,
                    "szobaszam": 2,
                    "emelet": 0,
                    "epitesi_ev": 1972,
                    "allapot": "Felujitando",
                    "futes": "Tavfutes",
                    "elhelyezkedes": "Agglomeracio",
                    "erkely": 0,
                    "lift": 0,
                    "ar_ft": 11_500_000,
                },
                # Érvénytelen: szobaszám > 6
                {
                    "alapterulet_nm": 140,
                    "szobaszam": 9,
                    "emelet": 1,
                    "epitesi_ev": 2010,
                    "allapot": "Jo",
                    "futes": "Gazcirko",
                    "elhelyezkedes": "Zoldovezet",
                    "erkely": 1,
                    "lift": 0,
                    "ar_ft": 78_000_000,
                },
                # Statisztikai kiugró érték (IQR szűréshez: az érvényes 33-250 m2 határon belül, de extrém 245 m2)
                {
                    "alapterulet_nm": 245,
                    "szobaszam": 6,
                    "emelet": 1,
                    "epitesi_ev": 2018,
                    "allapot": "Ujszeru",
                    "futes": "Hoszivattyu",
                    "elhelyezkedes": "Zoldovezet",
                    "erkely": 1,
                    "lift": 1,
                    "ar_ft": 98_500_000,
                },
                # Statisztikai kiugró érték (IQR szűréshez: extrém 238 m2 alapterület)
                {
                    "alapterulet_nm": 238,
                    "szobaszam": 5,
                    "emelet": 2,
                    "epitesi_ev": 2015,
                    "allapot": "Jo",
                    "futes": "Gazcirko",
                    "elhelyezkedes": "Belvaros",
                    "erkely": 1,
                    "lift": 1,
                    "ar_ft": 96_000_000,
                },
            ]
        )

        # 3. Duplikált sorok hozzáadása (7 darab meglévő tiszta sor megismétlése)
        duplikalt_sorok = lakas_df.iloc[[1, 5, 10, 25, 40, 60, 85]].copy()

        teljes_df = pd.concat(
            [lakas_df, hibas_es_kiugro_rekordok, duplikalt_sorok], ignore_index=True
        )
        return teljes_df


def minta_csv_generalasa(csv_file_utvonal: str | Path | None = None) -> Path:
    """
    Legenerálja és elmenti a minta CSV adatállományt a megadott útvonalra
    (alapértelmezetten: `data/ingatlanok.csv`).
    """
    projekt_gyoker = Path(__file__).resolve().parent.parent
    if csv_file_utvonal is None:
        cel_utvonal = projekt_gyoker / "data" / "ingatlanok.csv"
    else:
        cel_utvonal = Path(csv_file_utvonal)

    os.makedirs(cel_utvonal.parent, exist_ok=True)

    generator = MintaAdatGenerator(random_seed=42)
    lakas_df = generator.adatallomany_letrehozasa(tiszta_sorok_szama=245)
    lakas_df.to_csv(cel_utvonal, index=False, encoding="utf-8")

    return cel_utvonal


if __name__ == "__main__":
    mentett_utvonal = minta_csv_generalasa()
    print(f"Minta adatállomány sikeresen létrehozva: {mentett_utvonal}")
