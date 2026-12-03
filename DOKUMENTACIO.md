# Szakmai Dokumentáció — Magyar Lakásár-becslő Rendszer

**Tantárgy:** Haladó programozás  
**Készítették:**
- **Lázár Ákos** (Neptun-kód: `EUVG2G`)
- **Kovács Balázs** (Neptun-kód: `LVA07D`)

---

## 1. A megoldandó probléma és az adatforrás

A magyar lakáspiacon az eladási árakat egyszerre több műszaki, méretbeli és elhelyezkedési tényező határozza meg. Projektünk célja egy olyan reprodukálható, 100%-ban offline működő Python rendszer létrehozása, amely magyar nyelvű, forint alapú lakásadatok alapján elvégzi az adatok tisztítását, statisztikai feltárását (EDA), két regressziós modell összehasonlítását, valamint egy interaktív webes felületen valós idejű árbecslést nyújt.

### Adatforrás (`data/ingatlanok.csv`)
- **Forrás és generálás:** A projekten belüli `src/minta_data_generalas.py` (`MintaAdatGenerator` osztály) egy fix véletlenszám-mag (`random_seed=42`) segítségével 262 soros, reális magyarországi társasházi piaci viszonyokat tükröző CSV fájlt állít elő.
- **Változók:** `alapterulet_nm`, `szobaszam`, `emelet`, `epitesi_ev`, `allapot`, `futes`, `elhelyezkedes`, `erkely`, `lift` (bemeneti jellemzők) és `ar_ft` (célváltozó, forintban).
- **Adatminőségi tesztesetek:** A nyers adatállomány szándékosan tartalmaz ~6% hiányzó cellát (`NaN`), 7 duplikált rekordot, 3 hiányzó célváltozójú sort, 8 érvénytelen tartományba eső rekordot és statisztikai kiugró értékeket, hogy az adattisztítási folyamat hatása számszerűsíthető és bemutatható legyen.
- **Bővíthetőség:** A felhasználó a webes felületről egyesével rögzíthet új valós ingatlanokat, vagy feltölthet saját magyar nyelvű CSV fájlt is (vesszős `,` vagy pontosvesszős `;` elválasztó automatikus felismerésével).

---

## 2. Az adatok előkészítése és tisztítása (`src/adat_feldolgozas.py`)

Az `AdatFeldolgozo` osztály az alábbi lépésekben tisztítja meg az adatállományt:

1. **Duplikátumok eltávolítása:** `df.duplicated()` segítségével (**7 sor eltávolítva**).
2. **Hiányzó célváltozó (`ar_ft`) eldobása:** Felügyelt tanításnál a célváltozó nélküli rekordok nem használhatók fel (**3 sor eltávolítva**).
3. **Érvényességi tartományok ellenőrzése:**
   - `alapterulet_nm`: **33 – 250 m²**
   - `szobaszam`: **1 – 6 db**
   - `emelet`: **0 – 3. emelet**
   - `epitesi_ev`: **1965 – 2026**
   - `ar_ft`: **20 000 000 – 100 000 000 Ft**
   - Kategorikus oszlopok (`allapot`, `futes`, `elhelyezkedes`) értéklistájának ellenőrzése (**8 hibás sor eltávolítva**).
4. **Hiányzó értékek pótlása (Imputáció):**
   - Numerikus jellemzők: oszlop **mediánjával**.
   - Kategorikus jellemzők: oszlop **móduszával** (leggyakoribb értékével).
   - Összesen **33 hiányzó mező** került pótlásra.
5. **Statisztikai kiugró értékek (outliers) szűrése (IQR módszer):**
   - Az `alapterulet_nm` és az `ar_ft` oszlopokon az interkvartilis terjedelem ($IQR = Q_3 - Q_1$) alapján a $[Q_1 - 1.5 \cdot IQR,\; Q_3 + 1.5 \cdot IQR]$ tartományon kívüli extrém értékek eltávolítása (**5 sor eltávolítva**).
6. **Kategorikus változók kódolása (`src/modellezes.py`):**
   - One-Hot kódolás `pandas.get_dummies(..., dtype=float)` segítségével, a tanítási oszlopstruktúra eltárolásával (`self.kodolt_oszlopok`), hogy egyedi predikciókor a `reindex(..., fill_value=0.0)` garantálja a pontos oszlopegyezést.

**Végeredmény:** 262 nyers rekordból **239 tiszta, gépi tanulásra kész rekord** marad.

---

## 3. Választott modellek, tanítás és tesztelés módja (`src/modellezes.py`)

Az `IngatlanModellezo` osztály két, eltérő működési elvű regressziós modellt hasonlít össze:

1. **Lineáris Regresszió (`sklearn.linear_model.LinearRegression`):**
   - Paraméteres, additív modell, amely minden bemeneti jellemzőhöz egy közvetlen forintbeli együtthatót (`coef_`) rendel. Előnye a teljes átláthatóság és alacsony variancia.
2. **Random Forest Regresszió (`sklearn.ensemble.RandomForestRegressor`):**
   - Nemlineáris, 100 döntési fából (`n_estimators=100`, `random_state=42`) álló ensemble (bagging) modell, amely összetett jellemző-kölcsönhatásokat is képes megtanulni, és közvetlenül megadja a `feature_importances_` értékeket.

### Tanítás és kiértékelés
- **Adatfelosztás:** `train_test_split(..., test_size=0.20, random_state=42)` → **191 tanító (80%)** és **48 teszt (20%)** lakás.
- **Teljesítménymutatók:**
  - **MSE** (Mean Squared Error — Átlagos négyzetes hiba)
  - **RMSE** (Root Mean Squared Error — Négyzetes átlaghiba, Ft-ban)
  - **MAE** (Mean Absolute Error — Átlagos abszolút hiba, Ft-ban)
  - **Teszt $R^2$ és Tanító $R^2$** (Determinációs együttható a túlillesztés/alulillesztés vizsgálatához)

---

## 4. Eredmények és szakmai értelmezés

### 4.1. Modell-összehasonlítás a teszthalmazon

| Regressziós Modell | MSE | RMSE (Ft) | MAE (Ft) | Teszt R² | Tanító R² | Tanító − Teszt R² |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Lineáris Regresszió** (Legpontosabb) | 14 850 842 191 534 | **3 853 679 Ft** | **2 621 364 Ft** | **0.9442** | 0.9696 | +0.0254 |
| **Random Forest Regresszió** (100 fa) | 54 383 572 812 500 | 7 374 522 Ft | 5 769 854 Ft | 0.7957 | 0.9723 | +0.1766 |

![Valós vs becsült ár](eredmenyek/valos_vs_becsult.png)

### 4.2. Az eredmények szakmai értelmezése
1. **Miért teljesít jobban a Lineáris Regresszió ezen az adathalmazon?**
   - A Lineáris Regresszió átlagosan mindössze **2,62 millió Ft** abszolút hibával (MAE) és **0,9442-es Teszt R²** értékkel becsüli meg a korábban nem látott tesztlakások árát. A tanító (0,9696) és teszt (0,9442) $R^2$ közötti minimális, `+0,0254`-es eltérés azt bizonyítja, hogy a modell **jól általánosít és nem illeszkedik túl**.
   - A Random Forest Regresszió a tanítóhalmazon nagyon magas illeszkedést ér el (`0,9723`), de a 48 elemű teszthalmazon alacsonyabb (`0,7957`) értéket mutat (`+0,1766` különbség). Ez klasszikus példája annak, hogy kisebb elemszámú (191 tanító sor), döntően lineáris/additív árképzésű adathalmazon a mély döntési fákból álló Random Forest **enyhe túlillesztésre (overfitting)** hajlamos.
2. **A lakásárat leginkább meghatározó tényezők (Feature Importance és együtthatók):**
   - **Random Forest (`feature_importances_`):** Messze a legmeghatározóbb tényező az **alapterület (`61,97%`)**, amelyet az **építési év (`17,50%`)**, a **felújítandó állapot (`3,32%`)**, a **szobaszám (`1,83%`)** és az **agglomerációs elhelyezkedés (`1,78%`)** követ.
   - **Lineáris Regresszió (`coef_`):** Minden egyéb tényező változatlansága mellett a legnagyobb negatív hatása a **felújítandó állapotnak (−8,08 M Ft)** és az **agglomerációs elhelyezkedésnek (−5,61 M Ft)** van, míg a legnagyobb pozitív árfelárat az **újszerű állapot (+7,40 M Ft)**, a **belvárosi fekvés (+6,13 M Ft)** és a **hőszivattyús fűtés (+4,11 M Ft)** jelenti.

![Fontos tényezők](eredmenyek/fontos_tenyezok.png)

---

## 5. Rendszerarchitektúra és modulok

- **`src/minta_data_generalas.py` (`MintaAdatGenerator`):** Reprodukálható magyar lakáspiaci CSV adatállomány generálása.
- **`src/adat_feldolgozas.py` (`AdatFeldolgozo`):** CSV beolvasás, automatikus szeparátor- és kódolásfelismerés, validálás, adattisztítás, új rekord mentése, saját CSV aktiválása és alaphelyzet visszaállítása.
- **`src/modellezes.py` (`IngatlanModellezo`):** One-Hot kódolás, 80/20 split, `LinearRegression` és `RandomForestRegressor` tanítása, metrikák és egyedi lakás árbecslése.
- **`src/vizualizacio.py` (`VizualizacioKeszito`):** Tisztán `matplotlib` alapú ábrák előállítása webes `base64` formátumban, Colab `Figure` objektumként és PNG exporttal (`eredmenyek/`).
- **`app.py` (`LakasarBecsloAlkalmazas` + Flask route-ok):** Többfüles webes dashboard backendje (`/`, `/becsles`, `/uj_ingatlan`, `/csv_feltoltes`, `/alaphelyzet`, `/minta_csv_letoltes`), amely a teljes tisztított adatlistát átadja a felületnek.
- **`templates/index.html`, `static/style.css`, `static/script.js`:** Modern világos, 100% offline, oldal-újratöltés nélküli (`fetch`) kliensoldali felület:
  - **1. fül:** Ingatlan árbecslő űrlap, eredménykártyák és különálló, minden lakásparamétert tartalmazó **„Új valós ingatlan hozzáadása”** űrlap (a becslőből történő átmásolás lehetőségével).
  - **2. fül:** CSV feltöltés/visszaállítás, adattisztítási KPI kártyák, leíró statisztikák, Matplotlib korrelációs és eloszlásdiagramok, valamint a **teljes tisztított adathalmaz** interaktív, mezőnkénti szűrőpanellel (alapterület, szobaszám, emelet, építési év, állapot, fűtés, elhelyezkedés, erkély, lift és ár szerint).
  - **3. fül:** Modellek összehasonlítása (MSE, RMSE, MAE, Teszt R², Tanító R²), valós vs. becsült ár grafikonok és Feature Importance elemzés.
- **`colab_futtatas.ipynb`:** Google Colab futtató notebook közvetlen elemzéssel és külső API nélküli Flask webes indítással.

---

## 6. Kétfős munkamegosztás és felelősségi körök

A projektet két csapattag valósította meg külön Git fejlesztői ágakon (`feature/adat-es-ml` és `feature/web-es-vizualizacio`), fokozatos, több napra elosztott fejlesztési lépésekben (fejenként legalább 5-5 érdemi kommitban). A szóbeli védésre mindkét hallgató áttekintette és elsajátította a teljes projekt működését.

| Csapattag | Neptun-kód | Fejlesztői Git ág | Felelősségi terület és modulok |
| :--- | :---: | :---: | :--- |
| **Lázár Ákos** | `EUVG2G` | `feature/adat-es-ml` | Projektalapok, `requirements.txt`, `.gitignore`, mintaadat-generátor (`src/minta_data_generalas.py`), adatbetöltő és adattisztító modul (`src/adat_feldolgozas.py`), regressziós modellező modul (`src/modellezes.py`), Google Colab notebook (`colab_futtatas.ipynb`). |
| **Kovács Balázs** | `LVA07D` | `feature/web-es-vizualizacio` | Matplotlib vizualizációs modul (`src/vizualizacio.py`) és mentett eredményábrák (`eredmenyek/`), Flask backend végpontok (`app.py`), többfüles HTML5 dashboard (`templates/index.html`), offline CSS stíluslap (`static/style.css`), kliensoldali Vanilla JS logika (`static/script.js`), dokumentációk (`README.md`, `DOKUMENTACIO.md`, `AI_USAGE.md`). |
