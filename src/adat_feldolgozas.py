"""
Adatbetöltési, validálási és adattisztítási modul a Lakásár-becslő rendszerhez.

Kezeli a lokális `data/ingatlanok.csv` (vagy felhasználó által feltöltött) CSV
állományok beolvasását, az automatikus elválasztójel-felismerést (`,` vagy `;`),
a duplikátumok és hiányzó célváltozók eltávolítását, a hiányzó értékek mediánnal
és módusszal történő pótlását, a tartomány-ellenőrzést, az IQR alapú kiugróérték-
szűrést, valamint az új lakásrekordok mentését.

Készítették: Lázár Ákos (EUVG2G) és Kovács Balázs (LVA07D)
"""

import csv
import io
from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd

from src.minta_data_generalas import minta_csv_generalasa


class AdatFeldolgozo:
    """
    Magyar nyelvű, forint alapú lakásadatok betöltéséért, tisztításáért és
    karbantartásáért felelős osztály.
    """

    KOTELEZO_OSZLOPOK = [
        "alapterulet_nm",
        "szobaszam",
        "emelet",
        "epitesi_ev",
        "allapot",
        "futes",
        "elhelyezkedes",
        "erkely",
        "lift",
        "ar_ft",
    ]

    NUMERIKUS_JELLEMZOK = [
        "alapterulet_nm",
        "szobaszam",
        "emelet",
        "epitesi_ev",
        "erkely",
        "lift",
    ]

    KATEGORIKUS_JELLEMZOK = [
        "allapot",
        "futes",
        "elhelyezkedes",
    ]

    ERVENYES_KATEGORIAK = {
        "allapot": ["Felujitando", "Atlagos", "Jo", "Ujszeru"],
        "futes": ["Tavfutes", "Gazcirko", "Elektromos", "Hoszivattyu"],
        "elhelyezkedes": ["Belvaros", "Zoldovezet", "Kulvaros", "Agglomeracio"],
    }

    # Felhasználó által meghatározott érvényességi tartományok
    ERVENYESSEGI_HATAROK = {
        "alapterulet_nm": (33.0, 250.0),
        "szobaszam": (1.0, 6.0),
        "emelet": (0.0, 3.0),
        "epitesi_ev": (1965.0, 2026.0),
        "erkely": (0.0, 1.0),
        "lift": (0.0, 1.0),
        "ar_ft": (20_000_000.0, 100_000_000.0),
    }

    def __init__(self, csv_file_utvonal: str | Path | None = None) -> None:
        """Inicializálja az adatfeldolgozót és biztosítja az induló CSV meglétét."""
        projekt_gyoker = Path(__file__).resolve().parent.parent
        if csv_file_utvonal is None:
            self.csv_file_utvonal = projekt_gyoker / "data" / "ingatlanok.csv"
        else:
            self.csv_file_utvonal = Path(csv_file_utvonal)

        if not self.csv_file_utvonal.exists():
            minta_csv_generalasa(self.csv_file_utvonal)

    @staticmethod
    def _elvalaszto_felismerese(mintaszoveg: str) -> str:
        """Automatikusan felismeri a CSV elválasztó karakterét (vessző vagy pontosvessző)."""
        elso_sor = mintaszoveg.splitlines()[0] if mintaszoveg.splitlines() else ""
        if elso_sor.count(";") > elso_sor.count(","):
            return ";"
        try:
            sniffer = csv.Sniffer()
            dialektus = sniffer.sniff(elso_sor, delimiters=",;")
            return dialektus.delimiter
        except csv.Error:
            return ","

    def nyers_adat_betoltese(self) -> pd.DataFrame:
        """Betölti a nyers CSV fájlt UTF-8 / UTF-8-SIG kódolással és automatikus szeparátorral."""
        if not self.csv_file_utvonal.exists():
            minta_csv_generalasa(self.csv_file_utvonal)

        nyers_szoveg = self.csv_file_utvonal.read_text(encoding="utf-8-sig")
        elvalaszto = self._elvalaszto_felismerese(nyers_szoveg)
        lakas_df = pd.read_csv(io.StringIO(nyers_szoveg), sep=elvalaszto)
        lakas_df.columns = [str(oszlop).strip() for oszlop in lakas_df.columns]
        return lakas_df

    def adat_tisztitasa(self, nyers_df: pd.DataFrame | None = None) -> tuple[pd.DataFrame, dict[str, Any]]:
        """
        Végrehajtja a teljes adattisztítási folyamatot:
        1. Duplikátumok eltávolítása.
        2. Hiányzó célváltozójú (`ar_ft`) sorok eltávolítása.
        3. Érvénytelen tartományba eső (pl. negatív ár, 0 m², <33 m², emelet >3 stb.) sorok kiszűrése.
        4. Hiányzó numerikus értékek pótlása mediánnal, kategorikus értékek pótlása módusszal.
        5. Extrém kiugró értékek (outliers) szűrése IQR (interkvartilis terjedelem) módszerrel.

        Visszatér a tisztított DataFrame-mel és a strukturált tisztítási jelentés szótárral.
        """
        if nyers_df is None:
            lakas_df = self.nyers_adat_betoltese().copy()
        else:
            lakas_df = nyers_df.copy()

        eredeti_sorok_szama = int(len(lakas_df))

        # Típuskonverzió a numerikus oszlopokra (az esetleges szöveges hibák NaN-ná alakítása)
        for oszlop in self.NUMERIKUS_JELLEMZOK + ["ar_ft"]:
            if oszlop in lakas_df.columns:
                lakas_df[oszlop] = pd.to_numeric(lakas_df[oszlop], errors="coerce")

        for oszlop in self.KATEGORIKUS_JELLEMZOK:
            if oszlop in lakas_df.columns:
                lakas_df[oszlop] = (
                    lakas_df[oszlop]
                    .astype("object")
                    .where(lakas_df[oszlop].notna(), np.nan)
                )

        # 1. Duplikátumok eltávolítása
        duplikatum_maszk = lakas_df.duplicated()
        eltavolitott_duplikatumok = int(duplikatum_maszk.sum())
        lakas_df = lakas_df.loc[~duplikatum_maszk].copy()

        # 2. Hiányzó célváltozójú (ar_ft) sorok eldobása
        hianyzo_ar_maszk = lakas_df["ar_ft"].isna()
        hianyzo_celvaltozo_sorok = int(hianyzo_ar_maszk.sum())
        lakas_df = lakas_df.loc[~hianyzo_ar_maszk].copy()

        # 3. Érvénytelen rekordok kiszűrése a megadott határértékek alapján
        # (A még nem NaN értékekre ellenőrizzük a tartományt, hogy a hibás adatokat ne pótoljuk)
        ervenytelen_maszk = pd.Series(False, index=lakas_df.index)
        for oszlop, (min_ertek, max_ertek) in self.ERVENYESSEGI_HATAROK.items():
            nem_ures = lakas_df[oszlop].notna()
            oszlop_hiba = nem_ures & (
                (lakas_df[oszlop] < min_ertek) | (lakas_df[oszlop] > max_ertek)
            )
            ervenytelen_maszk = ervenytelen_maszk | oszlop_hiba

        for oszlop, megengedett_lista in self.ERVENYES_KATEGORIAK.items():
            nem_ures = lakas_df[oszlop].notna()
            kategoria_hiba = nem_ures & (~lakas_df[oszlop].isin(megengedett_lista))
            ervenytelen_maszk = ervenytelen_maszk | kategoria_hiba

        ervenytelen_sorok_szama = int(ervenytelen_maszk.sum())
        lakas_df = lakas_df.loc[~ervenytelen_maszk].copy()

        # 4. Hiányzó értékek pótlása (mediánnal numerikusnál, módusszal kategorikusnál)
        potolt_hianyzo_ertekek: dict[str, int] = {}
        osszes_potolt_ertek = 0

        for oszlop in self.NUMERIKUS_JELLEMZOK:
            hianyzo_db = int(lakas_df[oszlop].isna().sum())
            potolt_hianyzo_ertekek[oszlop] = hianyzo_db
            osszes_potolt_ertek += hianyzo_db
            if hianyzo_db > 0:
                median_ertek = float(lakas_df[oszlop].median())
                lakas_df[oszlop] = lakas_df[oszlop].fillna(median_ertek)

        for oszlop in self.KATEGORIKUS_JELLEMZOK:
            hianyzo_db = int(lakas_df[oszlop].isna().sum())
            potolt_hianyzo_ertekek[oszlop] = hianyzo_db
            osszes_potolt_ertek += hianyzo_db
            if hianyzo_db > 0:
                modusz_sorozat = lakas_df[oszlop].mode(dropna=True)
                modusz_ertek = (
                    str(modusz_sorozat.iloc[0])
                    if not modusz_sorozat.empty
                    else self.ERVENYES_KATEGORIAK[oszlop][0]
                )
                lakas_df[oszlop] = lakas_df[oszlop].fillna(modusz_ertek)

        # 5. Extrém kiugró értékek (outliers) szűrése IQR módszerrel az alapterület és ár oszlopokon
        iqr_kiugro_maszk = pd.Series(False, index=lakas_df.index)
        for iqr_oszlop in ["alapterulet_nm", "ar_ft"]:
            q1 = float(lakas_df[iqr_oszlop].quantile(0.25))
            q3 = float(lakas_df[iqr_oszlop].quantile(0.75))
            iqr = q3 - q1
            also_hatar = q1 - 1.5 * iqr
            felso_hatar = q3 + 1.5 * iqr
            iqr_kiugro_maszk = iqr_kiugro_maszk | (
                (lakas_df[iqr_oszlop] < also_hatar) | (lakas_df[iqr_oszlop] > felso_hatar)
            )

        iqr_kiugro_sorok_szama = int(iqr_kiugro_maszk.sum())
        lakas_df = lakas_df.loc[~iqr_kiugro_maszk].copy()

        # Egész típusok visszaállítása a tiszta táblázatban
        egesz_oszlopok = [
            "alapterulet_nm",
            "szobaszam",
            "emelet",
            "epitesi_ev",
            "erkely",
            "lift",
            "ar_ft",
        ]
        for oszlop in egesz_oszlopok:
            lakas_df[oszlop] = lakas_df[oszlop].round().astype(int)

        lakas_df = lakas_df.reset_index(drop=True)
        vegso_tiszta_sorok_szama = int(len(lakas_df))

        tisztitasi_osszefoglalo = {
            "eredeti_sorok_szama": eredeti_sorok_szama,
            "eltavolitott_duplikatumok": eltavolitott_duplikatumok,
            "hianyzo_celvaltozo_sorok": hianyzo_celvaltozo_sorok,
            "ervenytelen_sorok_szama": ervenytelen_sorok_szama,
            "iqr_kiugro_sorok_szama": iqr_kiugro_sorok_szama,
            "hibas_es_kiugro_sorok_osszesen": (
                hianyzo_celvaltozo_sorok + ervenytelen_sorok_szama + iqr_kiugro_sorok_szama
            ),
            "potolt_hianyzo_ertekek_oszloponkent": potolt_hianyzo_ertekek,
            "osszes_potolt_hianyzo_ertek": osszes_potolt_ertek,
            "vegso_tiszta_sorok_szama": vegso_tiszta_sorok_szama,
            "ervenyessegi_szabalyok": {
                "alapterulet_nm": "33 – 250 m²",
                "szobaszam": "1 – 6 szoba",
                "emelet": "0 – 3. emelet",
                "epitesi_ev": "1965 – 2026",
                "ar_ft": "20 000 000 – 100 000 000 Ft",
            },
        }

        return lakas_df, tisztitasi_osszefoglalo

    def leiro_statisztikak_szamitasa(self, tisztitott_df: pd.DataFrame) -> list[dict[str, Any]]:
        """Kiszámítja a fő numerikus oszlopok leíró statisztikáit (min, max, átlag, medián, szórás)."""
        oszlop_cimkek = {
            "alapterulet_nm": ("Alapterület", "m²"),
            "szobaszam": ("Szobaszám", "db"),
            "emelet": ("Emelet", "szint"),
            "epitesi_ev": ("Építési év", "év"),
            "ar_ft": ("Ingatlan ára", "Ft"),
        }

        statisztika_lista: list[dict[str, Any]] = []
        for oszlop, (megnevezes, mertekegyseg) in oszlop_cimkek.items():
            sorozat = tisztitott_df[oszlop]
            statisztika_lista.append(
                {
                    "oszlop": oszlop,
                    "megnevezes": megnevezes,
                    "mertekegyseg": mertekegyseg,
                    "min": float(sorozat.min()),
                    "max": float(sorozat.max()),
                    "atlag": float(sorozat.mean()),
                    "median": float(sorozat.median()),
                    "szoras": float(sorozat.std()),
                }
            )
        return statisztika_lista

    def bemenet_validalasa(
        self, bemeneti_data: dict[str, Any], ar_kotelezo: bool = False
    ) -> tuple[bool, str, dict[str, Any]]:
        """
        Validálja a webes űrlapról érkező egyedi lakásparamétereket a megadott
        tartományok alapján.
        """
        try:
            alapterulet_nm = int(float(bemeneti_data.get("alapterulet_nm", 0)))
            szobaszam = int(float(bemeneti_data.get("szobaszam", 0)))
            emelet = int(float(bemeneti_data.get("emelet", -1)))
            epitesi_ev = int(float(bemeneti_data.get("epitesi_ev", 0)))
            allapot = str(bemeneti_data.get("allapot", "")).strip()
            futes = str(bemeneti_data.get("futes", "")).strip()
            elhelyezkedes = str(bemeneti_data.get("elhelyezkedes", "")).strip()
            erkely = int(float(bemeneti_data.get("erkely", 0)))
            lift = int(float(bemeneti_data.get("lift", 0)))
        except (ValueError, TypeError):
            return False, "Kérjük, minden numerikus mezőbe érvényes számot adjon meg!", {}

        if not (33 <= alapterulet_nm <= 250):
            return False, "Az alapterületnek 33 és 250 m² között kell lennie!", {}
        if not (1 <= szobaszam <= 6):
            return False, "A szobaszámnak 1 és 6 között kell lennie!", {}
        if not (0 <= emelet <= 3):
            return False, "Az emeletnek 0 (földszint) és 3 között kell lennie!", {}
        if not (1965 <= epitesi_ev <= 2026):
            return False, "Az építési évnek 1965 és 2026 között kell lennie!", {}
        if allapot not in self.ERVENYES_KATEGORIAK["allapot"]:
            return False, "Érvénytelen állapot kategória!", {}
        if futes not in self.ERVENYES_KATEGORIAK["futes"]:
            return False, "Érvénytelen fűtési típus!", {}
        if elhelyezkedes not in self.ERVENYES_KATEGORIAK["elhelyezkedes"]:
            return False, "Érvénytelen elhelyezkedés kategória!", {}
        if erkely not in (0, 1) or lift not in (0, 1):
            return False, "Az erkély és lift mezők értéke csak 0 vagy 1 lehet!", {}

        tisztitott_rekord: dict[str, Any] = {
            "alapterulet_nm": alapterulet_nm,
            "szobaszam": szobaszam,
            "emelet": emelet,
            "epitesi_ev": epitesi_ev,
            "allapot": allapot,
            "futes": futes,
            "elhelyezkedes": elhelyezkedes,
            "erkely": erkely,
            "lift": lift,
        }

        if ar_kotelezo:
            try:
                ar_ft = int(float(bemeneti_data.get("ar_ft", 0)))
            except (ValueError, TypeError):
                return False, "Kérjük, adjon meg érvényes eladási árat forintban!", {}
            if not (20_000_000 <= ar_ft <= 100_000_000):
                return (
                    False,
                    "A valós eladási árnak 20 000 000 Ft és 100 000 000 Ft között kell lennie!",
                    {},
                )
            tisztitott_rekord["ar_ft"] = ar_ft

        return True, "Sikeres validáció.", tisztitott_rekord

    def uj_lakas_hozzaadasa(self, bemeneti_data: dict[str, Any]) -> tuple[bool, str]:
        """Validál és hozzáfűz egy új valós lakásrekordot a `data/ingatlanok.csv` fájlhoz."""
        ervenyes, uzenet, rekord = self.bemenet_validalasa(bemeneti_data, ar_kotelezo=True)
        if not ervenyes:
            return False, uzenet

        aktualis_df = self.nyers_adat_betoltese()
        uj_sor_df = pd.DataFrame([rekord])
        frissitett_df = pd.concat([aktualis_df, uj_sor_df], ignore_index=True)
        frissitett_df.to_csv(self.csv_file_utvonal, index=False, encoding="utf-8")
        return True, "Az új ingatlan sikeresen bekerült az adatállományba, a modellek újratanultak!"

    def feltoltott_csv_feldolgozasa_es_csereje(
        self, file_tartalom_bytes: bytes
    ) -> tuple[bool, str]:
        """
        Ellenőrzi a felhasználó által feltöltött CSV fájlt (UTF-8 / UTF-8-SIG / Latin-2,
        `;` vagy `,` elválasztó), majd lecseréli vele az aktív `data/ingatlanok.csv` fájlt.
        """
        dekodolt_szoveg = None
        for kodolas in ("utf-8-sig", "utf-8", "cp1250", "latin2"):
            try:
                dekodolt_szoveg = file_tartalom_bytes.decode(kodolas)
                break
            except UnicodeDecodeError:
                continue

        if not dekodolt_szoveg:
            return False, "A feltöltött fájl karakterkódolása nem értelmezhető (használjon UTF-8 CSV-t)."

        elvalaszto = self._elvalaszto_felismerese(dekodolt_szoveg)
        try:
            feltoltott_df = pd.read_csv(io.StringIO(dekodolt_szoveg), sep=elvalaszto)
        except Exception as hiba:
            return False, f"Hiba a CSV fájl olvasásakor: {hiba}"

        feltoltott_df.columns = [str(c).strip() for c in feltoltott_df.columns]
        hianyzo_oszlopok = [
            oszlop for oszlop in self.KOTELEZO_OSZLOPOK if oszlop not in feltoltott_df.columns
        ]
        if hianyzo_oszlopok:
            return (
                False,
                f"A feltöltött CSV-ből hiányoznak a következő kötelező oszlopok: {', '.join(hianyzo_oszlopok)}",
            )

        feltoltott_df = feltoltott_df[self.KOTELEZO_OSZLOPOK].copy()
        tisztitott_df, _ = self.adat_tisztitasa(feltoltott_df)
        if len(tisztitott_df) < 15:
            return (
                False,
                "A feltöltött CSV a tisztítás után kevesebb mint 15 érvényes sort tartalmaz, "
                "ami nem elegendő a gépi tanulási modellek megbízható tanításához!",
            )

        feltoltott_df.to_csv(self.csv_file_utvonal, index=False, encoding="utf-8")
        return (
            True,
            f"A saját CSV adatállomány sikeresen betöltve ({len(feltoltott_df)} nyers sor, "
            f"{len(tisztitott_df)} tisztított sor)!",
        )

    def alapertelmezett_adatok_visszaallitasa(self) -> Path:
        """Visszaállítja a `data/ingatlanok.csv` fájlt az eredeti, beépített mintaállapotra."""
        return minta_csv_generalasa(self.csv_file_utvonal)

    @staticmethod
    def minta_csv_sablon_generalasa() -> str:
        """Előállít egy letölthető, magyar nyelvű minta CSV sablont néhány példa sorral."""
        minta_sorok = [
            {
                "alapterulet_nm": 58,
                "szobaszam": 2,
                "emelet": 1,
                "epitesi_ev": 2004,
                "allapot": "Jo",
                "futes": "Gazcirko",
                "elhelyezkedes": "Zoldovezet",
                "erkely": 1,
                "lift": 1,
                "ar_ft": 52500000,
            },
            {
                "alapterulet_nm": 74,
                "szobaszam": 3,
                "emelet": 2,
                "epitesi_ev": 2018,
                "allapot": "Ujszeru",
                "futes": "Hoszivattyu",
                "elhelyezkedes": "Belvaros",
                "erkely": 1,
                "lift": 1,
                "ar_ft": 72900000,
            },
            {
                "alapterulet_nm": 46,
                "szobaszam": 2,
                "emelet": 0,
                "epitesi_ev": 1979,
                "allapot": "Felujitando",
                "futes": "Tavfutes",
                "elhelyezkedes": "Kulvaros",
                "erkely": 0,
                "lift": 0,
                "ar_ft": 34800000,
            },
        ]
        sablon_df = pd.DataFrame(minta_sorok)
        return sablon_df.to_csv(index=False)
