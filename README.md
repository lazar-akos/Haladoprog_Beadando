# Magyar Lakásár-becslő és Adatelemző Rendszer

**Tantárgy:** Haladó programozás (Egyetemi projektfeladat)  
**Csapattagok:**
- **Lázár Ákos** (`EUVG2G`) — GitHub: `lazar-akos`
- **Kovács Balázs** (`LVA07D`)

---

## 1. A projekt célja és áttekintése

A **Magyar Lakásár-becslő Rendszer** egy Python 3 nyelven készült, 100%-ban offline működő adatelemzési, gépi tanulási és webes dashboard alkalmazás. A projekt egy valós magyarországi ingatlanpiaci problémát old meg: lakások jellemzői (alapterület, szobaszám, emelet, építési év, műszaki állapot, fűtés típusa, elhelyezkedés, erkély, lift) alapján becsüli meg azok várható eladási árát **forintban**.

### Főbb funkciók és technológiai elvek
- **100% offline, reprodukálható működés:** Nem használ külső API-t, külső adatbázist, ngrok-ot vagy külső CDN-t (saját CSS és Vanilla JS).
- **Engedélyezett könyvtárak:** `numpy`, `pandas`, `scikit-learn`, `matplotlib`, `flask` (és Python Standard Library).
- **Automatikus adattisztítási pipeline:** Duplikátumok eltávolítása, hiányzó célváltozójú sorok törlése, érvényességi határok ellenőrzése (`33–250 m²`, `1–6 szoba`, `0–3. emelet`, `1965–2026`, `20M–100M Ft`), hiányzó értékek pótlása mediánnal és módusszal, valamint IQR alapú kiugróérték-szűrés.
- **Két regressziós modell összehasonlítása:** `LinearRegression` vs. `RandomForestRegressor` (80% tanító / 20% teszt felosztás, MSE, RMSE, MAE, Teszt R² és Tanító R² kiértékelés).
- **Többfüles Flask Webes Dashboard:** Oldal-újratöltés nélküli (`fetch`) árbecslés, saját teljes paraméteres űrlappal történő új valós ingatlan rögzítése (automatikus újratanítással), saját CSV feltöltése és alapértelmezett adatállomány visszaállítása, valamint a **teljes tisztított adathalmaz** mezőnkénti (alapterület, szobaszám, emelet, építési év, állapot, fűtés, elhelyezkedés, erkély, lift, ár) szűrése.
- **Mesterséges intelligencia használatának dokumentációja:** Lásd az [AI_USAGE.md](AI_USAGE.md) fájlt.
- **Részletes szakmai dokumentáció és munkamegosztás:** Lásd a [DOKUMENTACIO.md](DOKUMENTACIO.md) fájlt.

---

## 2. Könyvtárszerkezet

```text
lakasar_becslo/
├── app.py                      # Flask webalkalmazás belépési pontja (VS Code és Colab kompatibilis)
├── colab_futtatas.ipynb        # Google Colab notebook (elemzés + webes dashboard indítás API nélkül)
├── requirements.txt            # Szükséges Python csomagok listája
├── README.md                   # Projekt leírása, eredmények, futtatási útmutató
├── DOKUMENTACIO.md             # Részletes szakmai és ML dokumentáció + 2 fős munkamegosztás
├── AI_USAGE.md                 # Mesterséges intelligencia (MI) eszközök használatának dokumentációja
├── .gitignore                  # Gitből kizárt ideiglenes fájlok (__pycache__, .venv)
├── data/
│   └── ingatlanok.csv          # Belső magyar, forint alapú CSV adatállomány (262 nyers rekord)
├── eredmenyek/                 # Lementett Matplotlib elemzési és kiértékelési ábrák (PNG)
│   ├── korrelacios_hoterkep.png
│   ├── eloszlas_diagramok.png
│   ├── valos_vs_becsult.png
│   └── fontos_tenyezok.png
├── src/
│   ├── __init__.py
│   ├── minta_data_generalas.py # Induló magyar CSV generálása (hiányzó, duplikált és hibás adatokkal)
│   ├── adat_feldolgozas.py     # Betöltés, validálás, adattisztítás, hiányzó értékek kezelése, mentés
│   ├── modellezes.py           # Lineáris Regresszió, Random Forest, metrikák, predikció
│   └── vizualizacio.py         # Tisztán Matplotlib ábrák (webes base64 + PNG export)
├── templates/
│   └── index.html              # Többfüles magyar webes dashboard
└── static/
    ├── style.css               # Saját, offline stíluslap
    └── script.js               # Fülváltás és oldal-újratöltés nélküli kliensoldali vezérlés
```

---

## 3. Főbb eredmények és ábrák

### 3.1. Adattisztítás összefoglalása (`data/ingatlanok.csv`)
- **Nyers rekordok száma:** 262 db
- **Eltávolított duplikátumok:** 7 db
- **Hiányzó célváltozójú (`ar_ft`) sorok:** 3 db
- **Érvénytelen (határon kívüli) sorok:** 8 db
- **IQR módszerrel kiszűrt statisztikai kiugró sorok:** 5 db
- **Mediánnal / módusszal pótolt hiányzó mezők:** 33 db
- **Végső tisztított adathalmaz:** **239 db lakás** (191 tanító / 48 teszt)

### 3.2. Regressziós modellek összehasonlítása (80% tanító / 20% teszt)

| Regressziós Modell | MSE | RMSE (Ft) | MAE (Ft) | Teszt R² | Tanító R² | Túlillesztés (Tanító − Teszt R²) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Lineáris Regresszió** ⭐ | 14 850 842 191 534 | **3 853 679 Ft** | **2 621 364 Ft** | **0.9442** | 0.9696 | +0.0254 |
| **Random Forest Regresszió** (100 fa) | 54 383 572 812 500 | 7 374 522 Ft | 5 769 854 Ft | 0.7957 | 0.9723 | +0.1766 |

> **Következtetés:** A 239 rekordos tisztított adathalmazon a **Lineáris Regresszió** bizonyult pontosabbnak (Teszt R² = `0.9442`, MAE ≈ `2,62 M Ft`), és gyakorlatilag nincs túlillesztés. A **Random Forest** a kisebb mintaszámon magas Tanító R² (`0.9723`) mellett mérsékelt túlillesztést mutat (Teszt R² = `0.7957`).

### 3.3. Lementett Matplotlib ábrák (`eredmenyek/`)

#### Korrelációs hőtérkép
![Korrelációs hőtérkép](eredmenyek/korrelacios_hoterkep.png)

#### Eloszlásdiagramok és piaci összefüggések
![Eloszlásdiagramok](eredmenyek/eloszlas_diagramok.png)

#### Valós vs. becsült lakásárak (teszthalmaz)
![Valós vs becsült ár](eredmenyek/valos_vs_becsult.png)

#### Fontos tényezők (Feature Importance és Lineáris együtthatók)
![Fontos tényezők](eredmenyek/fontos_tenyezok.png)

---

## 4. Futtatási útmutató — Saját gépen (VS Code / Terminál)

### 4.1. Előfeltételek
- **Python 3.10+** telepítve a gépen.

### 4.2. Virtuális környezet létrehozása és csomagok telepítése

**Windows (PowerShell / CMD):**
```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4.3. (Opcionális) Mintaadatok és statikus ábrák újragenerálása
```bash
python -m src.minta_data_generalas
python -m src.vizualizacio
```

### 4.4. A Flask webalkalmazás elindítása
```bash
python app.py
```
Ezután nyissa meg a böngészőben: **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 5. Futtatási útmutató — Google Colabon

1. Nyissa meg a [Google Colab](https://colab.research.google.com/) felületét, és töltse be a `colab_futtatas.ipynb` notebookot.
2. Klónozza a GitHub repository-t (vagy töltse fel a projekt fájlokat a Colab munkakönyvtárába).
3. Futtassa a cellákat sorrendben (**Futásidő -> Összes futtatása**):
   - A 2–5. cellák lefutattják az adattisztítást, a modellek kiértékelését, megjelenítik a 4 Matplotlib ábrát és egy egyedi árbecslést.
   - A 6. cella háttérszálon elindítja a Flask szervert, és külső API kulcs nélkül megjeleníti a webes dashboardot a `google.colab.output.serve_kernel_port_as_iframe(5000)` / `serve_kernel_port_as_window(5000)` függvényekkel.
