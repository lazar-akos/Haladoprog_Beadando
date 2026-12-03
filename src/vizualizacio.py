"""
Vizualizációs modul a Lakásár-becslő rendszerhez.

Kizárólag a `matplotlib` könyvtár használatával (Seaborn és Plotly nélkül!)
állítja elő a webes dashboardon és a Google Colab notebookban megjelenített
diagramokat:
1. Korrelációs hőtérkép (Pearson-korrelációs mátrix `imshow` + `colorbar` + cellaértékek).
2. Eloszlásdiagramok (Lakásárak hisztogramja, Alapterület vs. Ár szórásdiagram,
   Átlagár elhelyezkedés és állapot szerint).
3. Valós vs. becsült ár diagram mindkét regressziós modellre ($y = x$ ideális egyenessel).
4. Fontos tényezők (Feature Importance és Lineáris Regresszió együtthatók) diagramja.

Készítették: Lázár Ákos (EUVG2G) és Kovács Balázs (LVA07D)
"""

import base64
import io
from pathlib import Path
from typing import Any
import matplotlib

# Nem-interaktív backend a Flask szerver szálbiztos képalkotásához
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


class VizualizacioKeszito:
    """Tisztán Matplotlib alapú diagramokat készítő osztály."""

    SZIN_ELSODLEGES = "#2563eb"
    SZIN_MASODLAGOS = "#0d9488"
    SZIN_KIEMELT = "#d97706"
    SZIN_SOTET = "#1e293b"
    SZIN_RACS = "#e2e8f0"

    NUMERIKUS_MAGYAR_CIMKEK = {
        "alapterulet_nm": "Alapterület (m²)",
        "szobaszam": "Szobaszám",
        "emelet": "Emelet",
        "epitesi_ev": "Építési év",
        "erkely": "Erkély",
        "lift": "Lift",
        "ar_ft": "Ár (Ft)",
    }

    @staticmethod
    def _abra_base64_kodolasa(fig: plt.Figure) -> str:
        """Elmenti a Matplotlib Figure objektumot PNG-ként base64 karakterláncba."""
        puffer = io.BytesIO()
        fig.savefig(puffer, format="png", dpi=115, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        puffer.seek(0)
        kodolt_kep = base64.b64encode(puffer.read()).decode("utf-8")
        return f"data:image/png;base64,{kodolt_kep}"

    def korrelacios_hoterkep_keszitese(
        self, tisztitott_df: pd.DataFrame, base64_kimenet: bool = True
    ) -> str | plt.Figure:
        """
        Elkészíti a numerikus jellemzők és az `ar_ft` közötti Pearson-korrelációs
        hőtérképet tisztán Matplotlib `imshow` és `colorbar` segítségével.
        """
        oszlopok = [
            "alapterulet_nm",
            "szobaszam",
            "emelet",
            "epitesi_ev",
            "erkely",
            "lift",
            "ar_ft",
        ]
        korrelacio_matrix = tisztitott_df[oszlopok].corr(method="pearson")
        magyar_cimkek = [self.NUMERIKUS_MAGYAR_CIMKEK[c] for c in oszlopok]

        fig, ax = plt.subplots(figsize=(8.2, 6.6))
        kep = ax.imshow(korrelacio_matrix.values, cmap="coolwarm", vmin=-1.0, vmax=1.0)

        szinskala = fig.colorbar(kep, ax=ax, fraction=0.046, pad=0.04)
        szinskala.set_label("Pearson-korrelációs együttható (r)", fontsize=10)

        ax.set_xticks(np.arange(len(magyar_cimkek)))
        ax.set_yticks(np.arange(len(magyar_cimkek)))
        ax.set_xticklabels(magyar_cimkek, rotation=30, ha="right", fontsize=9.5)
        ax.set_yticklabels(magyar_cimkek, fontsize=9.5)

        # Pontos számértékek kiírása az egyes cellákba
        for i in range(len(oszlopok)):
            for j in range(len(oszlopok)):
                ertek = float(korrelacio_matrix.values[i, j])
                szoveg_szin = "white" if abs(ertek) > 0.55 else self.SZIN_SOTET
                ax.text(
                    j,
                    i,
                    f"{ertek:.2f}",
                    ha="center",
                    va="center",
                    color=szoveg_szin,
                    fontsize=9.5,
                    fontweight="bold",
                )

        ax.set_title(
            "Numerikus jellemzők és a lakásár Pearson-korrelációs hőtérképe",
            fontsize=12.5,
            fontweight="bold",
            pad=14,
            color=self.SZIN_SOTET,
        )
        fig.tight_layout()

        if base64_kimenet:
            return self._abra_base64_kodolasa(fig)
        return fig

    def eloszlas_diagramok_keszitese(
        self, tisztitott_df: pd.DataFrame, base64_kimenet: bool = True
    ) -> str | plt.Figure:
        """
        2x2-es Matplotlib ábrát készít:
        1. Lakásárak eloszlása (hisztogram, millió Ft-ban)
        2. Alapterület vs. Lakásár szórásdiagram (scatter plot + trendvonal)
        3. Átlagár elhelyezkedés szerint (oszlopdiagram)
        4. Átlagár az ingatlan állapota szerint (oszlopdiagram)
        """
        fig, tengelyek = plt.subplots(2, 2, figsize=(12.5, 8.8))
        arak_millio = tisztitott_df["ar_ft"] / 1_000_000.0

        # 1. Hisztogram: Lakásárak eloszlása
        ax1 = tengelyek[0, 0]
        ax1.hist(
            arak_millio,
            bins=18,
            color=self.SZIN_ELSODLEGES,
            edgecolor="white",
            alpha=0.88,
        )
        atlag_ar = float(arak_millio.mean())
        ax1.axvline(
            atlag_ar,
            color=self.SZIN_KIEMELT,
            linestyle="--",
            linewidth=2,
            label=f"Átlag: {atlag_ar:.1f} M Ft",
        )
        ax1.set_title("Lakásárak eloszlása (Hisztogram)", fontsize=11, fontweight="bold")
        ax1.set_xlabel("Eladási ár (Millió Ft)")
        ax1.set_ylabel("Ingatlanok száma (db)")
        ax1.grid(axis="y", linestyle=":", color=self.SZIN_RACS)
        ax1.legend(loc="upper right")

        # 2. Szórásdiagram: Alapterület vs. Ár
        ax2 = tengelyek[0, 1]
        alapterulet = tisztitott_df["alapterulet_nm"]
        ax2.scatter(
            alapterulet,
            arak_millio,
            color=self.SZIN_MASODLAGOS,
            alpha=0.68,
            edgecolors="white",
            s=48,
        )
        meredekseg, tengelymetszet = np.polyfit(alapterulet, arak_millio, 1)
        x_vonal = np.linspace(float(alapterulet.min()), float(alapterulet.max()), 100)
        ax2.plot(
            x_vonal,
            meredekseg * x_vonal + tengelymetszet,
            color=self.SZIN_KIEMELT,
            linewidth=2,
            label="Lineáris trend",
        )
        ax2.set_title("Alapterület és lakásár kapcsolata", fontsize=11, fontweight="bold")
        ax2.set_xlabel("Alapterület (m²)")
        ax2.set_ylabel("Eladási ár (Millió Ft)")
        ax2.grid(True, linestyle=":", color=self.SZIN_RACS)
        ax2.legend(loc="upper left")

        # 3. Oszlopdiagram: Átlagár elhelyezkedés szerint
        ax3 = tengelyek[1, 0]
        hely_atlag = (
            tisztitott_df.groupby("elhelyezkedes")["ar_ft"]
            .mean()
            .sort_values(ascending=False)
            / 1_000_000.0
        )
        hely_szinek = ["#1d4ed8", "#2563eb", "#3b82f6", "#60a5fa"][: len(hely_atlag)]
        oszlopok_3 = ax3.bar(hely_atlag.index, hely_atlag.values, color=hely_szinek, width=0.58)
        ax3.set_title("Átlagos lakásár elhelyezkedés szerint", fontsize=11, fontweight="bold")
        ax3.set_xlabel("Elhelyezkedés")
        ax3.set_ylabel("Átlagár (Millió Ft)")
        ax3.grid(axis="y", linestyle=":", color=self.SZIN_RACS)
        for oszlop_elem in oszlopok_3:
            magassag = oszlop_elem.get_height()
            ax3.text(
                oszlop_elem.get_x() + oszlop_elem.get_width() / 2.0,
                magassag + 0.8,
                f"{magassag:.1f} M",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold",
            )
        ax3.set_ylim(0, float(hely_atlag.max()) * 1.16)

        # 4. Oszlopdiagram: Átlagár állapot szerint
        ax4 = tengelyek[1, 1]
        sorrend = [
            k
            for k in ["Felujitando", "Atlagos", "Jo", "Ujszeru"]
            if k in tisztitott_df["allapot"].unique()
        ]
        allapot_atlag = (
            tisztitott_df.groupby("allapot")["ar_ft"].mean().reindex(sorrend) / 1_000_000.0
        )
        allapot_szinek = ["#64748b", "#0ea5e9", "#10b981", "#059669"][: len(allapot_atlag)]
        oszlopok_4 = ax4.bar(
            allapot_atlag.index, allapot_atlag.values, color=allapot_szinek, width=0.58
        )
        ax4.set_title("Átlagos lakásár műszaki állapot szerint", fontsize=11, fontweight="bold")
        ax4.set_xlabel("Ingatlan állapota")
        ax4.set_ylabel("Átlagár (Millió Ft)")
        ax4.grid(axis="y", linestyle=":", color=self.SZIN_RACS)
        for oszlop_elem in oszlopok_4:
            magassag = oszlop_elem.get_height()
            ax4.text(
                oszlop_elem.get_x() + oszlop_elem.get_width() / 2.0,
                magassag + 0.8,
                f"{magassag:.1f} M",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold",
            )
        ax4.set_ylim(0, float(allapot_atlag.max()) * 1.16)

        fig.tight_layout(pad=2.0)
        if base64_kimenet:
            return self._abra_base64_kodolasa(fig)
        return fig

    def valos_vs_becsult_diagram_keszitese(
        self,
        teszt_adatok: dict[str, np.ndarray],
        metrikak: dict[str, Any],
        base64_kimenet: bool = True,
    ) -> str | plt.Figure:
        """
        Valós vs. becsült ár szórásdiagram mindkét modellre a teszthalmazon,
        az ideális $y = x$ referenciaegyenest is feltüntetve.
        """
        y_valos_m = teszt_adatok["y_teszt_valos"] / 1_000_000.0
        lin_pred_m = teszt_adatok["lin_teszt_becsult"] / 1_000_000.0
        rf_pred_m = teszt_adatok["rf_teszt_becsult"] / 1_000_000.0

        min_hatar = float(min(y_valos_m.min(), lin_pred_m.min(), rf_pred_m.min())) - 2.0
        max_hatar = float(max(y_valos_m.max(), lin_pred_m.max(), rf_pred_m.max())) + 2.0

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.2))

        # 1. Lineáris Regresszió
        ax1.scatter(
            y_valos_m,
            lin_pred_m,
            color=self.SZIN_ELSODLEGES,
            alpha=0.75,
            edgecolors="white",
            s=55,
            label="Teszt lakások",
        )
        ax1.plot(
            [min_hatar, max_hatar],
            [min_hatar, max_hatar],
            color="#dc2626",
            linestyle="--",
            linewidth=2,
            label="Ideális becslés (y = x)",
        )
        lin_r2 = metrikak["linearis_regresszio"]["teszt_r2"]
        lin_mae_m = metrikak["linearis_regresszio"]["mae"] / 1_000_000.0
        ax1.set_title(
            f"Lineáris Regresszió (Teszt R² = {lin_r2:.3f}, MAE = {lin_mae_m:.2f} M Ft)",
            fontsize=11,
            fontweight="bold",
        )
        ax1.set_xlabel("Valós ár (Millió Ft)")
        ax1.set_ylabel("Becsült ár (Millió Ft)")
        ax1.set_xlim(min_hatar, max_hatar)
        ax1.set_ylim(min_hatar, max_hatar)
        ax1.grid(True, linestyle=":", color=self.SZIN_RACS)
        ax1.legend(loc="upper left")

        # 2. Random Forest Regresszió
        ax2.scatter(
            y_valos_m,
            rf_pred_m,
            color=self.SZIN_MASODLAGOS,
            alpha=0.75,
            edgecolors="white",
            s=55,
            label="Teszt lakások",
        )
        ax2.plot(
            [min_hatar, max_hatar],
            [min_hatar, max_hatar],
            color="#dc2626",
            linestyle="--",
            linewidth=2,
            label="Ideális becslés (y = x)",
        )
        rf_r2 = metrikak["random_forest"]["teszt_r2"]
        rf_mae_m = metrikak["random_forest"]["mae"] / 1_000_000.0
        ax2.set_title(
            f"Random Forest Regresszió (Teszt R² = {rf_r2:.3f}, MAE = {rf_mae_m:.2f} M Ft)",
            fontsize=11,
            fontweight="bold",
        )
        ax2.set_xlabel("Valós ár (Millió Ft)")
        ax2.set_ylabel("Becsült ár (Millió Ft)")
        ax2.set_xlim(min_hatar, max_hatar)
        ax2.set_ylim(min_hatar, max_hatar)
        ax2.grid(True, linestyle=":", color=self.SZIN_RACS)
        ax2.legend(loc="upper left")

        fig.tight_layout(pad=1.8)
        if base64_kimenet:
            return self._abra_base64_kodolasa(fig)
        return fig

    def fontos_tenyezok_diagram_keszitese(
        self, fontos_tenyezok: dict[str, Any], base64_kimenet: bool = True
    ) -> str | plt.Figure:
        """
        Kétpaneles vízszintes oszlopdiagram:
        - Bal oldal: Random Forest `feature_importances_` (legfontosabb 10 tényező %-ban).
        - Jobb oldal: Lineáris Regresszió `coef_` együtthatói (Millió Ft-ban).
        """
        rf_top = fontos_tenyezok["random_forest_fontossag"][:10][::-1]
        lin_top = fontos_tenyezok["linearis_egyutthatok"][:10][::-1]

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.6))

        # 1. Random Forest Feature Importance
        rf_cimkek = [elem["cimke"] for elem in rf_top]
        rf_ertekek = [elem["fontossag_szazalek"] for elem in rf_top]
        savok_1 = ax1.barh(rf_cimkek, rf_ertekek, color=self.SZIN_MASODLAGOS, height=0.62)
        ax1.set_title(
            "Random Forest: Jellemzők relatív fontossága (%)",
            fontsize=11,
            fontweight="bold",
        )
        ax1.set_xlabel("Fontossági súly (%)")
        ax1.grid(axis="x", linestyle=":", color=self.SZIN_RACS)
        max_rf = max(rf_ertekek) if rf_ertekek else 10.0
        ax1.set_xlim(0, max_rf * 1.2)
        for sav in savok_1:
            szelesseg = sav.get_width()
            ax1.text(
                szelesseg + max_rf * 0.02,
                sav.get_y() + sav.get_height() / 2.0,
                f"{szelesseg:.1f}%",
                va="center",
                ha="left",
                fontsize=8.8,
                fontweight="bold",
            )

        # 2. Lineáris Regresszió együtthatók (coef_)
        lin_cimkek = [elem["cimke"] for elem in lin_top]
        lin_ertekek = [elem["egyutthato_millio_ft"] for elem in lin_top]
        lin_szinek = [
            self.SZIN_ELSODLEGES if ertek >= 0 else "#ef4444" for ertek in lin_ertekek
        ]
        savok_2 = ax2.barh(lin_cimkek, lin_ertekek, color=lin_szinek, height=0.62)
        ax2.axvline(0, color=self.SZIN_SOTET, linewidth=1)
        ax2.set_title(
            "Lineáris Regresszió: Együtthatók hatása (Millió Ft)",
            fontsize=11,
            fontweight="bold",
        )
        ax2.set_xlabel("Árra gyakorolt közvetlen hatás (Millió Ft)")
        ax2.grid(axis="x", linestyle=":", color=self.SZIN_RACS)

        min_lin = min(lin_ertekek) if lin_ertekek else -5.0
        max_lin = max(lin_ertekek) if lin_ertekek else 5.0
        terjedelem = max(abs(min_lin), abs(max_lin), 1.0)
        ax2.set_xlim(min_lin - terjedelem * 0.28, max_lin + terjedelem * 0.28)

        for sav in savok_2:
            szelesseg = sav.get_width()
            eltolas = terjedelem * 0.03 if szelesseg >= 0 else -terjedelem * 0.03
            igazitas = "left" if szelesseg >= 0 else "right"
            ax2.text(
                szelesseg + eltolas,
                sav.get_y() + sav.get_height() / 2.0,
                f"{szelesseg:+.2f} M",
                va="center",
                ha=igazitas,
                fontsize=8.8,
                fontweight="bold",
            )

        fig.tight_layout(pad=2.0)
        if base64_kimenet:
            return self._abra_base64_kodolasa(fig)
        return fig

    def abrak_mentese_fajlba(
        self,
        tisztitott_df: pd.DataFrame,
        teszt_adatok: dict[str, np.ndarray],
        metrikak: dict[str, Any],
        fontos_tenyezok: dict[str, Any],
        kimeneti_mappa: str | Path | None = None,
    ) -> dict[str, Path]:
        """
        Elmenti mind a négy fő Matplotlib diagramot PNG fájlként a megadott
        mappába (alapértelmezetten: `eredmenyek/`), hogy a GitHub repository
        önmagában is tartalmazza a legfontosabb eredményábrákat.
        """
        projekt_gyoker = Path(__file__).resolve().parent.parent
        cel_mappa = Path(kimeneti_mappa) if kimeneti_mappa else projekt_gyoker / "eredmenyek"
        cel_mappa.mkdir(parents=True, exist_ok=True)

        abrak_konfig = {
            "korrelacios_hoterkep.png": self.korrelacios_hoterkep_keszitese(
                tisztitott_df, base64_kimenet=False
            ),
            "eloszlas_diagramok.png": self.eloszlas_diagramok_keszitese(
                tisztitott_df, base64_kimenet=False
            ),
            "valos_vs_becsult.png": self.valos_vs_becsult_diagram_keszitese(
                teszt_adatok, metrikak, base64_kimenet=False
            ),
            "fontos_tenyezok.png": self.fontos_tenyezok_diagram_keszitese(
                fontos_tenyezok, base64_kimenet=False
            ),
        }

        mentett_utvonalak: dict[str, Path] = {}
        for file_nev, fig in abrak_konfig.items():
            teljes_utvonal = cel_mappa / file_nev
            fig.savefig(teljes_utvonal, format="png", dpi=130, bbox_inches="tight", facecolor="white")
            plt.close(fig)
            mentett_utvonalak[file_nev] = teljes_utvonal

        return mentett_utvonalak


if __name__ == "__main__":
    from src.adat_feldolgozas import AdatFeldolgozo
    from src.modellezes import IngatlanModellezo

    adat_feldolgozo = AdatFeldolgozo()
    tiszta_df, _ = adat_feldolgozo.adat_tisztitasa()

    modellezo = IngatlanModellezo(random_state=42)
    modell_metrikak = modellezo.modellek_tanitasa_es_kiertekelese(tiszta_df)

    viz = VizualizacioKeszito()
    mentett = viz.abrak_mentese_fajlba(
        tiszta_df,
        modellezo.teszt_adatok,
        modell_metrikak,
        modellezo.fontos_tenyezok,
    )
    for nev, utvonal in mentett.items():
        print(f"Ábra elmentve: {nev} -> {utvonal}")
