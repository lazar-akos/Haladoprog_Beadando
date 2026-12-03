"""
Flask webalkalmazás belépési pontja a Lakásár-becslő rendszerhez.

Ez a modul köti össze az adatfeldolgozási (`src.adat_feldolgozas`), a gépi
tanulási (`src.modellezes`) és a vizualizációs (`src.vizualizacio`) rétegeket
a többfüles, teljesen offline működő webes dashboard felülettel.
Kompatibilis mind a lokális VS Code (`python app.py`), mind a Google Colab
környezettel (külső API-k nélkül).

Készítették: Lázár Ákos (EUVG2G) és Kovács Balázs (LVA07D)
"""

from pathlib import Path
from typing import Any
from flask import Flask, Response, jsonify, render_template, request

from src.adat_feldolgozas import AdatFeldolgozo
from src.modellezes import IngatlanModellezo
from src.vizualizacio import VizualizacioKeszito


class LakasarBecsloAlkalmazas:
    """
    A Lakásár-becslő rendszer állapotát (adatfeldolgozó, modellek, grafikonok)
    kezelő vezérlő osztály.
    """

    def __init__(self, csv_file_utvonal: str | Path | None = None) -> None:
        """Inicializálja a komponenseket és elvégzi az első adatbetöltést és tanítást."""
        self.adat_feldolgozo = AdatFeldolgozo(csv_file_utvonal=csv_file_utvonal)
        self.modellezo = IngatlanModellezo(random_state=42)
        self.vizualizacio = VizualizacioKeszito()

        self.tisztitott_df = None
        self.tisztitasi_osszefoglalo: dict[str, Any] = {}
        self.leiro_statisztikak: list[dict[str, Any]] = []
        self.metrikak: dict[str, Any] = {}
        self.diagramok: dict[str, str] = {}

        self.allapot_frissitese()

    def allapot_frissitese(self) -> dict[str, Any]:
        """
        Újraolvassa és megtisztítja az aktív CSV adatállományt, újratanítja a
        Lineáris Regresszió és a Random Forest Regresszió modelleket, valamint
        frissíti az összes Matplotlib diagramot.
        """
        self.tisztitott_df, self.tisztitasi_osszefoglalo = (
            self.adat_feldolgozo.adat_tisztitasa()
        )
        self.leiro_statisztikak = self.adat_feldolgozo.leiro_statisztikak_szamitasa(
            self.tisztitott_df
        )
        self.metrikak = self.modellezo.modellek_tanitasa_es_kiertekelese(
            self.tisztitott_df
        )

        self.diagramok = {
            "korrelacios_hoterkep": str(
                self.vizualizacio.korrelacios_hoterkep_keszitese(
                    self.tisztitott_df, base64_kimenet=True
                )
            ),
            "eloszlas_diagramok": str(
                self.vizualizacio.eloszlas_diagramok_keszitese(
                    self.tisztitott_df, base64_kimenet=True
                )
            ),
            "valos_vs_becsult_diagram": str(
                self.vizualizacio.valos_vs_becsult_diagram_keszitese(
                    self.modellezo.teszt_adatok, self.metrikak, base64_kimenet=True
                )
            ),
            "fontos_tenyezok_diagram": str(
                self.vizualizacio.fontos_tenyezok_diagram_keszitese(
                    self.modellezo.fontos_tenyezok, base64_kimenet=True
                )
            ),
        }
        return self.dashboard_adatok_lekerese()

    def dashboard_adatok_lekerese(self) -> dict[str, Any]:
        """Összeállítja a webes felület számára szükséges teljes adatszerkezetet."""
        tisztitott_sorok = self.tisztitott_df.to_dict(orient="records")
        return {
            "tisztitasi_osszefoglalo": self.tisztitasi_osszefoglalo,
            "leiro_statisztikak": self.leiro_statisztikak,
            "tisztitott_sorok": tisztitott_sorok,
            "metrikak": self.metrikak,
            "fontos_tenyezok": self.modellezo.fontos_tenyezok,
            "diagramok": self.diagramok,
        }


# Flask alkalmazás és vezérlő példányosítása
app = Flask(__name__)
rendszer = LakasarBecsloAlkalmazas()


@app.route("/", methods=["GET"])
def index_route() -> str:
    """Főoldal: betölti a többfüles magyar nyelvű webes dashboardot."""
    adatok = rendszer.dashboard_adatok_lekerese()
    return render_template("index.html", **adatok)


@app.route("/becsles", methods=["POST"])
def arbecsles_route() -> tuple[Response, int] | Response:
    """
    Egyedi lakás árbecslése oldal-újratöltés nélkül (lokális fetch hívás).
    Visszaadja a Lineáris Regresszió és a Random Forest becsült árát.
    """
    bemeneti_data = request.get_json(silent=True) or request.form.to_dict()
    ervenyes, uzenet, tisztitott_rekord = rendszer.adat_feldolgozo.bemenet_validalasa(
        bemeneti_data, ar_kotelezo=False
    )
    if not ervenyes:
        return jsonify({"sikeres": False, "uzenet": uzenet}), 400

    eredmeny = rendszer.modellezo.egyedi_lakas_arbecslese(tisztitott_rekord)
    return jsonify(
        {
            "sikeres": True,
            "uzenet": "Az árbecslés sikeresen elkészült!",
            "bemenet": tisztitott_rekord,
            "becsles": eredmeny,
        }
    )


@app.route("/uj_ingatlan", methods=["POST"])
def uj_ingatlan_route() -> tuple[Response, int] | Response:
    """
    Új valós ingatlan (eladási árral együtt) hozzáfűzése a `data/ingatlanok.csv`
    fájlhoz, majd a modellek és diagramok automatikus újraszámítása.
    """
    bemeneti_data = request.get_json(silent=True) or request.form.to_dict()
    sikeres, uzenet = rendszer.adat_feldolgozo.uj_lakas_hozzaadasa(bemeneti_data)
    if not sikeres:
        return jsonify({"sikeres": False, "uzenet": uzenet}), 400

    friss_adatok = rendszer.allapot_frissitese()
    return jsonify(
        {
            "sikeres": True,
            "uzenet": uzenet,
            "dashboard_adatok": friss_adatok,
        }
    )


@app.route("/csv_feltoltes", methods=["POST"])
def csv_feltoltes_route() -> tuple[Response, int] | Response:
    """
    Felhasználói magyar nyelvű CSV fájl feltöltése, az aktív `data/ingatlanok.csv`
    lecserélése, adattisztítás és a modellek újratanítása.
    """
    if "csv_file" not in request.files:
        return jsonify({"sikeres": False, "uzenet": "Nem található feltöltött CSV fájl!"}), 400

    feltoltott_file = request.files["csv_file"]
    if not feltoltott_file or not feltoltott_file.filename:
        return jsonify({"sikeres": False, "uzenet": "Kérjük, válasszon ki egy CSV fájlt!"}), 400

    file_bytes = feltoltott_file.read()
    sikeres, uzenet = rendszer.adat_feldolgozo.feltoltott_csv_feldolgozasa_es_csereje(
        file_bytes
    )
    if not sikeres:
        return jsonify({"sikeres": False, "uzenet": uzenet}), 400

    friss_adatok = rendszer.allapot_frissitese()
    return jsonify(
        {
            "sikeres": True,
            "uzenet": uzenet,
            "dashboard_adatok": friss_adatok,
        }
    )


@app.route("/alaphelyzet", methods=["POST"])
def alaphelyzet_route() -> Response:
    """
    Visszaállítja a beépített, alapértelmezett (~260 soros) magyar lakás-adatállományt,
    és újratanítja a modelleket.
    """
    rendszer.adat_feldolgozo.alapertelmezett_adatok_visszaallitasa()
    friss_adatok = rendszer.allapot_frissitese()
    return jsonify(
        {
            "sikeres": True,
            "uzenet": "Az alapértelmezett magyar ingatlan-adatállomány sikeresen visszaállítva!",
            "dashboard_adatok": friss_adatok,
        }
    )


@app.route("/minta_csv_letoltes", methods=["GET"])
def minta_csv_letoltes_route() -> Response:
    """Letölthető minta CSV sablont szolgáltat ki a felhasználónak."""
    sablon_tartalom = rendszer.adat_feldolgozo.minta_csv_sablon_generalasa()
    return Response(
        sablon_tartalom,
        mimetype="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": "attachment; filename=minta_ingatlanok_sablon.csv"
        },
    )


if __name__ == "__main__":
    print("Lakásár-becslő rendszer indítása: http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
