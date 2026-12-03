# Mesterséges Intelligencia (MI) használatának dokumentációja

**Tantárgy:** Haladó programozás  
**Projekt:** Magyar Lakásár-becslő és Adatelemző Rendszer  
**Csapattagok:** Lázár Ákos (`EUVG2G`) és Kovács Balázs (`LVA07D`)

---

## 1. Használt MI-eszközök

- **Google Antigravity (Gemini alapú fejlesztői asszisztens):** kódtervezés, moduláris Python architektúra kialakítása, dokumentáció- és sablongenerálás, hibakeresés.

*(Külső MI API-t maga a futó Python alkalmazás egyáltalán nem használ — a program 100%-ban offline, kizárólag `numpy`, `pandas`, `scikit-learn`, `matplotlib` és `flask` csomagokra épül.)*

---

## 2. Milyen feladatokra használtuk az MI-eszközt?

1. **Rendszerarchitektúra és modulbontás finomítása:** A saját magunk által megírt PRD (Product Requirements Document) specifikáció alapján a kód OOP-osztályokra (`MintaAdatGenerator`, `AdatFeldolgozo`, `IngatlanModellezo`, `VizualizacioKeszito`, `LakasarBecsloAlkalmazas`) bontása.
2. **Adattisztítási és gépi tanulási pipeline vázának elkészítése:** Hiányzó értékek mediánnal és módusszal való pótlása, IQR kiugróérték-szűrés, `pd.get_dummies` oszlopigazítás (`reindex`), valamint a Lineáris Regresszió és Random Forest metrikáinak kiszámítása.
3. **Tisztán Matplotlib alapú ábrák elkészítése:** Korrelációs hőtérkép (`imshow` + `colorbar` + cellaszövegek), 2×2-es eloszlásdiagram, valós vs. becsült ár diagram és Feature Importance vízszintes oszlopdiagramok `seaborn` és `plotly` nélkül.
4. **Offline Flask webes dashboard felület:** A háromfüles HTML5 sablon, a külső CDN nélküli CSS stíluslap és az oldal-újratöltés nélküli (`fetch`) kliensoldali JavaScript kód elkészítése.
5. **Dokumentáció és Git munkafolyamat megtervezése:** A `README.md`, a `DOKUMENTACIO.md`, az `AI_USAGE.md` és a 2 fős, külön ágas GitHub fejlesztési ütemterv összeállítása.

---

## 3. Fontosabb alkalmazott promptok

1. **Specifikáció (PRD) átvizsgálása és hiányosságok azonosítása:**
   > *„Készítettem egy PRD dokumentumot. Nézd át és kérdezz meg olyan dolgokról, amik kellenek a projekthez, de nem ír le a PRD. Plusz infó: ketten csináljuk a beadandót egyetemre és kommitelési terv is kell majd.”*
2. **Saját paraméterek és technológiai keretek megadása:**
   > *„1. két ember külön git ág, fejenként 5-5; 3. Lázár Ákos (EUVG2G) és Kovács Balázs (LVA07D) a két csapattag; 4. OOP is lehet; 6. Teljes csere az aktív adatállományban, külön mentett alapértelmezett CSV-vel; 7. alapterület 33–250 m², szobaszám 1–6, emelet 0–3, építés 1965–2026, ár 20 000 000 – 100 000 000 Ft; 8. Modern világos dashboard dizájn, oldal-újratöltés nélküli lokális hívásokkal.”*
3. **Oktatói projektkövetelmények ellenőrzése és kiegészítése:**
   > *„Ezt rakta ki a tanár úr követelménynek, nézd át, írd le mit kell csinálnom, illetve ami olyan, módosíts rajta. Jegyezd is meg a szabályokat a későbbi javítások miatt is.”*
4. **Webes felület (UX) továbbfejlesztése és adatböngésző bővítése:**
   > *„A kezdő oldalon a '(100% offline működés)' szöveg nem kell; az 'Új valós ingatlan hozzáadása az adatbázishoz' funkcióban lehessen minden lakás paramétert beállítani mint a becslő résznél; a 15 rekordos előnézet helyett legyen egy teljes lista, ami szűrővel egyes értékek szerint külön kereshető.”*

---

## 4. Kapott eredmények

- Teljes, PEP 8 szabványt követő, magyar nyelvű Python projektstruktúra (`src/`, `data/`, `templates/`, `static/`, `eredmenyek/`, `app.py`, `colab_futtatas.ipynb`).
- 262 soros, szándékosan zajos (duplikátumokat, hiányzó értékeket és határon kívüli rekordokat tartalmazó) mintaadat-generátor, amelyből az adattisztítás 239 tiszta rekordot állít elő.
- Összehasonlító regressziós kiértékelés a Lineáris Regresszió és a Random Forest Regresszió között (MSE, RMSE, MAE, Teszt $R^2$, Tanító $R^2$), valamint 4 darab lementett és a webes felületbe is beágyazott Matplotlib ábra.
- Google Colabon külső API és ngrok nélkül futtatható notebook és lokális VS Code-ból indítható Flask alkalmazás.

---

## 5. Saját ellenőrzés, döntések és módosítások

A generált megoldást nem változtatás nélkül vettük át, hanem a következő pontokon specifikáltuk, ellenőriztük és finomítottuk:

- **Saját követelményspecifikáció (PRD) kidolgozása:** Mi határoztuk meg a szigorú tantárgyi korlátokat (nincs külső API, nincs külső adatbázis, nincs `seaborn`/`plotly`, kizárólag Lineáris Regresszió és Random Forest, magyar/forint alapú adatok, kettős VS Code + Colab futtathatóság).
- **Érvényességi határok szigorítása:** Az MI által eredetileg javasolt tágabb határokat (pl. 15–350 m², 0–20. emelet, 1900–2026, 5M–500M Ft) mi módosítottuk a magyar társasházi piacra fókuszáló szigorúbb tartományokra (`33–250 m²`, `1–6 szoba`, `0–3. emelet`, `1965–2026`, `20M–100M Ft`), és ellenőriztük, hogy a mintaadat-generátor és az űrlap-validáció is pontosan ezeket kényszerítse ki.
- **Adatcsere viselkedésének meghatározása:** Saját döntésként kértük, hogy a feltöltött saját CSV fájl cserélje le az aktív adatállományt, miközben az eredeti adatállomány egy gombnyomással visszaállítható legyen.
- **Felhasználói felület iteratív finomítása:** A gyakorlati kipróbálás során saját UX-észrevételek alapján eltávolítottuk a felesleges fejlécszöveget, önálló, teljes paraméteres űrlapot készíttettünk az új valós ingatlanok rögzítéséhez, és a 15 soros előnézetet teljes, minden egyes értékre külön szűrhető tisztított adathalmaz-táblázatra cseréltettük.
- **Kód- és funkcióellenőrzés:** Mindkét csapattag áttekintette és lokálisan lefuttatta a kódot, ellenőrizve az adattisztítási számokat (duplikátumok, imputáció, IQR), a modellek metrikáit, a Flask végpontok működését, valamint a GitHub repository követelményeit (`AI_USAGE.md`, mentett PNG eredményábrák, `.gitignore`).
- **Közös felkészülés a védésre:** A forráskód minden modulját közösen átbeszéltük, hogy mindkét hallgató képes legyen a teljes projekt bármely részének elmagyarázására és kisebb helyszíni módosítására.
