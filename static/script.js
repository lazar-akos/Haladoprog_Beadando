/**
 * Lakásár-becslő rendszer — Kliensoldali Vanilla JavaScript
 * Kezeli a többfüles navigációt, az oldal-újratöltés nélküli árbecslést,
 * az új ingatlan teljes körű rögzítését, a CSV adatállományok cseréjét/visszaállítását,
 * valamint a teljes tisztított adathalmaz mezőnkénti szűrését.
 *
 * Készítették: Lázár Ákos (EUVG2G) és Kovács Balázs (LVA07D)
 */

document.addEventListener("DOMContentLoaded", () => {
    // 1. Fülváltás kezelése
    const tabGombok = document.querySelectorAll(".tab-btn");
    const tabPanelek = document.querySelectorAll(".tab-panel");

    tabGombok.forEach((gomb) => {
        gomb.addEventListener("click", () => {
            const celTabId = gomb.getAttribute("data-tab");
            tabGombok.forEach((b) => b.classList.remove("active"));
            tabPanelek.forEach((p) => p.classList.remove("active"));

            gomb.classList.add("active");
            const celPanel = document.getElementById(celTabId);
            if (celPanel) {
                celPanel.classList.add("active");
            }
        });
    });

    // Segédfüggvény: számok magyar ezres tagolású formázása
    function szamFormazas(ertek, tizedes = 0) {
        return Number(ertek).toLocaleString("hu-HU", {
            minimumFractionDigits: tizedes,
            maximumFractionDigits: tizedes,
        });
    }

    // Segédfüggvény: értesítési sáv megjelenítése
    const alertBanner = document.getElementById("global-alert");
    function uzenetMegjelenitese(szoveg, sikeres = true) {
        alertBanner.textContent = szoveg;
        alertBanner.className = `alert-banner ${sikeres ? "success" : "error"}`;
        setTimeout(() => {
            alertBanner.classList.add("hidden");
        }, 6500);
    }

    // Segédfüggvény: az árbecslő űrlap lakásparamétereinek kiolvasása
    function becsloUrlapKiolvasasa() {
        return {
            alapterulet_nm: document.getElementById("alapterulet_nm").value,
            szobaszam: document.getElementById("szobaszam").value,
            emelet: document.getElementById("emelet").value,
            epitesi_ev: document.getElementById("epitesi_ev").value,
            allapot: document.getElementById("allapot").value,
            futes: document.getElementById("futes").value,
            elhelyezkedes: document.getElementById("elhelyezkedes").value,
            erkely: document.getElementById("erkely").value,
            lift: document.getElementById("lift").value,
        };
    }

    // Segédfüggvény: az új ingatlan rögzítő űrlap összes paraméterének kiolvasása
    function ujIngatlanUrlapKiolvasasa() {
        return {
            alapterulet_nm: document.getElementById("uj_alapterulet_nm").value,
            szobaszam: document.getElementById("uj_szobaszam").value,
            emelet: document.getElementById("uj_emelet").value,
            epitesi_ev: document.getElementById("uj_epitesi_ev").value,
            allapot: document.getElementById("uj_allapot").value,
            futes: document.getElementById("uj_futes").value,
            elhelyezkedes: document.getElementById("uj_elhelyezkedes").value,
            erkely: document.getElementById("uj_erkely").value,
            lift: document.getElementById("uj_lift").value,
            ar_ft: document.getElementById("uj_valos_ar_ft").value,
        };
    }

    // 2. Teljes tisztított adathalmaz tárolása és kliensoldali mezőnkénti szűrése
    let teljesTisztitottLista = [];
    const kezdetiAdatElem = document.getElementById("kezdeti-tisztitott-adatok");
    if (kezdetiAdatElem && kezdetiAdatElem.textContent) {
        try {
            teljesTisztitottLista = JSON.parse(kezdetiAdatElem.textContent);
        } catch (hiba) {
            teljesTisztitottLista = [];
        }
    }

    const szuroMezoIdk = [
        "szuro-alapterulet-min",
        "szuro-alapterulet-max",
        "szuro-szobaszam",
        "szuro-emelet",
        "szuro-ev-min",
        "szuro-ev-max",
        "szuro-allapot",
        "szuro-futes",
        "szuro-elhelyezkedes",
        "szuro-erkely",
        "szuro-lift",
        "szuro-ar-min",
        "szuro-ar-max",
    ];

    function teljesTablaRenderelese(megjelenitendoSorok) {
        const tbody = document.querySelector("#teljes-adat-tabla tbody");
        const szamlalo = document.getElementById("szuro-talalat-szamlalo");

        if (szamlalo) {
            szamlalo.innerHTML =
                `Megjelenítve: <strong>${megjelenitendoSorok.length}</strong> / ${teljesTisztitottLista.length} ingatlan`;
        }

        tbody.innerHTML = "";
        if (megjelenitendoSorok.length === 0) {
            const uresTr = document.createElement("tr");
            uresTr.className = "empty-state-row";
            uresTr.innerHTML =
                '<td colspan="11">Nincs a megadott szűrési feltételeknek megfelelő ingatlan.</td>';
            tbody.appendChild(uresTr);
            return;
        }

        const fragment = document.createDocumentFragment();
        megjelenitendoSorok.forEach((sor, idx) => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td>${idx + 1}</td>
                <td>${sor.alapterulet_nm} m²</td>
                <td>${sor.szobaszam}</td>
                <td>${sor.emelet}.</td>
                <td>${sor.epitesi_ev}</td>
                <td>${sor.allapot}</td>
                <td>${sor.futes}</td>
                <td>${sor.elhelyezkedes}</td>
                <td>${Number(sor.erkely) === 1 ? "Igen" : "Nem"}</td>
                <td>${Number(sor.lift) === 1 ? "Igen" : "Nem"}</td>
                <td><strong>${szamFormazas(sor.ar_ft, 0)} Ft</strong></td>
            `;
            fragment.appendChild(tr);
        });
        tbody.appendChild(fragment);
    }

    function adathalmazSzurese() {
        const alapteruletMin = document.getElementById("szuro-alapterulet-min").value;
        const alapteruletMax = document.getElementById("szuro-alapterulet-max").value;
        const szobaszam = document.getElementById("szuro-szobaszam").value;
        const emelet = document.getElementById("szuro-emelet").value;
        const evMin = document.getElementById("szuro-ev-min").value;
        const evMax = document.getElementById("szuro-ev-max").value;
        const allapot = document.getElementById("szuro-allapot").value;
        const futes = document.getElementById("szuro-futes").value;
        const elhelyezkedes = document.getElementById("szuro-elhelyezkedes").value;
        const erkely = document.getElementById("szuro-erkely").value;
        const lift = document.getElementById("szuro-lift").value;
        const arMin = document.getElementById("szuro-ar-min").value;
        const arMax = document.getElementById("szuro-ar-max").value;

        const szurtLista = teljesTisztitottLista.filter((sor) => {
            if (alapteruletMin !== "" && Number(sor.alapterulet_nm) < Number(alapteruletMin)) return false;
            if (alapteruletMax !== "" && Number(sor.alapterulet_nm) > Number(alapteruletMax)) return false;
            if (szobaszam !== "" && Number(sor.szobaszam) !== Number(szobaszam)) return false;
            if (emelet !== "" && Number(sor.emelet) !== Number(emelet)) return false;
            if (evMin !== "" && Number(sor.epitesi_ev) < Number(evMin)) return false;
            if (evMax !== "" && Number(sor.epitesi_ev) > Number(evMax)) return false;
            if (allapot !== "" && String(sor.allapot) !== allapot) return false;
            if (futes !== "" && String(sor.futes) !== futes) return false;
            if (elhelyezkedes !== "" && String(sor.elhelyezkedes) !== elhelyezkedes) return false;
            if (erkely !== "" && Number(sor.erkely) !== Number(erkely)) return false;
            if (lift !== "" && Number(sor.lift) !== Number(lift)) return false;
            if (arMin !== "" && Number(sor.ar_ft) < Number(arMin)) return false;
            if (arMax !== "" && Number(sor.ar_ft) > Number(arMax)) return false;
            return true;
        });

        teljesTablaRenderelese(szurtLista);
    }

    szuroMezoIdk.forEach((mezoId) => {
        const elem = document.getElementById(mezoId);
        if (elem) {
            elem.addEventListener("input", adathalmazSzurese);
            elem.addEventListener("change", adathalmazSzurese);
        }
    });

    const btnSzurokTorlese = document.getElementById("btn-szurok-torlese");
    if (btnSzurokTorlese) {
        btnSzurokTorlese.addEventListener("click", () => {
            szuroMezoIdk.forEach((mezoId) => {
                const elem = document.getElementById(mezoId);
                if (elem) elem.value = "";
            });
            adathalmazSzurese();
        });
    }

    // 3. Árbecslés beküldése és megjelenítése
    const arbecsloForm = document.getElementById("arbecslo-form");

    async function arbecslesVegrehajtasa(automatikus = false) {
        const bemenet = becsloUrlapKiolvasasa();
        try {
            const valasz = await fetch("/becsles", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(bemenet),
            });
            const eredmeny = await valasz.json();

            if (!valasz.ok || !eredmeny.sikeres) {
                uzenetMegjelenitese(eredmeny.uzenet || "Hiba történt az árbecslés során.", false);
                return;
            }

            const b = eredmeny.becsles;

            document.getElementById("lin-ar-fokijelzo").textContent =
                `${szamFormazas(b.linearis_becsult_ar_ft)} Ft`;
            document.getElementById("lin-ar-millio").textContent =
                `(${szamFormazas(b.linearis_becsult_ar_millio, 2)} M Ft)`;
            document.getElementById("lin-nm-ar").textContent =
                `${szamFormazas(b.linearis_nm_ar_ft)} Ft/m²`;

            document.getElementById("rf-ar-fokijelzo").textContent =
                `${szamFormazas(b.random_forest_becsult_ar_ft)} Ft`;
            document.getElementById("rf-ar-millio").textContent =
                `(${szamFormazas(b.random_forest_becsult_ar_millio, 2)} M Ft)`;
            document.getElementById("rf-nm-ar").textContent =
                `${szamFormazas(b.random_forest_nm_ar_ft)} Ft/m²`;

            document.getElementById("modellek-elterese").textContent =
                `${szamFormazas(b.elteres_ft)} Ft (${szamFormazas(b.elteres_millio, 2)} M Ft | ${szamFormazas(b.elteres_szazalek, 2)}%)`;
            document.getElementById("pontosabb-modell-jelzo").textContent =
                b.pontosabb_model_nev;

            const boxLin = document.getElementById("pred-box-lin");
            const boxRf = document.getElementById("pred-box-rf");
            const tagLin = document.getElementById("tag-lin");
            const tagRf = document.getElementById("tag-rf");

            if (b.pontosabb_model_kulcs === "random_forest") {
                boxRf.classList.add("recommended");
                boxLin.classList.remove("recommended");
                tagRf.textContent = "Ajánlott (Pontosabb)";
                tagLin.textContent = "Modell #1";
            } else {
                boxLin.classList.add("recommended");
                boxRf.classList.remove("recommended");
                tagLin.textContent = "Ajánlott (Pontosabb)";
                tagRf.textContent = "Modell #2";
            }

            if (!automatikus) {
                uzenetMegjelenitese("Az árbecslés frissítve a megadott paraméterek alapján!", true);
            }
        } catch (hiba) {
            uzenetMegjelenitese("Hálózati hiba történt a helyi szerver elérésekor.", false);
        }
    }

    arbecsloForm.addEventListener("submit", (esemeny) => {
        esemeny.preventDefault();
        arbecslesVegrehajtasa(false);
    });

    // Oldal betöltésekor azonnal lefuttatjuk az alapértelmezett becslést
    arbecslesVegrehajtasa(true);

    // 4. Dashboard teljes dinamikus frissítése (új lakás vagy CSV csere után)
    function dashboardFelulirasa(adatok) {
        const t = adatok.tisztitasi_osszefoglalo;
        const m = adatok.metrikak;

        document.getElementById("header-tiszta-sorok").textContent =
            `${t.vegso_tiszta_sorok_szama} db lakás`;
        document.getElementById("header-jobb-modell").textContent = m.jobb_model_nev;

        document.getElementById("kpi-eredeti-sorok").textContent = t.eredeti_sorok_szama;
        document.getElementById("kpi-duplikatumok").textContent = t.eltavolitott_duplikatumok;
        document.getElementById("kpi-hibas-sorok").textContent = t.hibas_es_kiugro_sorok_osszesen;
        document.getElementById("kpi-hibas-reszletek").textContent =
            `Hiányzó ár: ${t.hianyzo_celvaltozo_sorok} | Határon kívüli: ${t.ervenytelen_sorok_szama} | IQR kiugró: ${t.iqr_kiugro_sorok_szama}`;
        document.getElementById("kpi-potolt-ertekek").textContent = t.osszes_potolt_hianyzo_ertek;
        document.getElementById("kpi-tiszta-sorok").textContent = t.vegso_tiszta_sorok_szama;

        // Pótolt hiányzó értékek oszloponként
        const potoltLista = document.getElementById("potolt-oszlopok-lista");
        potoltLista.innerHTML = "";
        Object.entries(t.potolt_hianyzo_ertekek_oszloponkent).forEach(([oszlop, db]) => {
            const chip = document.createElement("span");
            chip.className = "info-chip";
            chip.innerHTML = `${oszlop}: <strong>${db} db</strong>`;
            potoltLista.appendChild(chip);
        });

        // Leíró statisztikák táblázat
        const statTbody = document.querySelector("#statisztika-tabla tbody");
        statTbody.innerHTML = "";
        adatok.leiro_statisztikak.forEach((stat) => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td><strong>${stat.megnevezes}</strong> (${stat.mertekegyseg})</td>
                <td>${szamFormazas(stat.min, 0)}</td>
                <td>${szamFormazas(stat.max, 0)}</td>
                <td>${szamFormazas(stat.atlag, 1)}</td>
                <td>${szamFormazas(stat.median, 1)}</td>
                <td>${szamFormazas(stat.szoras, 1)}</td>
            `;
            statTbody.appendChild(tr);
        });

        // Teljes tisztított adathalmaz frissítése és az aktív szűrők újraalkalmazása
        teljesTisztitottLista = Array.isArray(adatok.tisztitott_sorok)
            ? adatok.tisztitott_sorok
            : [];
        adathalmazSzurese();

        // Modellek metrikái
        document.getElementById("span-tanito-db").textContent = m.tanito_elemszam;
        document.getElementById("span-teszt-db").textContent = m.teszt_elemszam;

        const lin = m.linearis_regresszio;
        const rf = m.random_forest;

        document.getElementById("cell-lin-mse").textContent = szamFormazas(lin.mse, 0);
        document.getElementById("cell-lin-rmse").textContent = `${szamFormazas(lin.rmse, 0)} Ft`;
        document.getElementById("cell-lin-mae").textContent = `${szamFormazas(lin.mae, 0)} Ft`;
        document.getElementById("cell-lin-teszt-r2").innerHTML = `<strong>${lin.teszt_r2.toFixed(4)}</strong>`;
        document.getElementById("cell-lin-tanito-r2").textContent = lin.tanito_r2.toFixed(4);
        document.getElementById("cell-lin-diff").textContent =
            `${lin.r2_kulonbseg >= 0 ? "+" : ""}${lin.r2_kulonbseg.toFixed(4)}`;
        document.getElementById("cell-lin-status").innerHTML = lin.legjobb
            ? '<span class="status-badge winner">Legpontosabb modell</span>'
            : '<span class="status-badge">Másodlagos modell</span>';

        document.getElementById("cell-rf-mse").textContent = szamFormazas(rf.mse, 0);
        document.getElementById("cell-rf-rmse").textContent = `${szamFormazas(rf.rmse, 0)} Ft`;
        document.getElementById("cell-rf-mae").textContent = `${szamFormazas(rf.mae, 0)} Ft`;
        document.getElementById("cell-rf-teszt-r2").innerHTML = `<strong>${rf.teszt_r2.toFixed(4)}</strong>`;
        document.getElementById("cell-rf-tanito-r2").textContent = rf.tanito_r2.toFixed(4);
        document.getElementById("cell-rf-diff").textContent =
            `${rf.r2_kulonbseg >= 0 ? "+" : ""}${rf.r2_kulonbseg.toFixed(4)}`;
        document.getElementById("cell-rf-status").innerHTML = rf.legjobb
            ? '<span class="status-badge winner">Legpontosabb modell</span>'
            : '<span class="status-badge">Másodlagos modell</span>';

        document.getElementById("row-lin").className = lin.legjobb ? "winner-row" : "";
        document.getElementById("row-rf").className = rf.legjobb ? "winner-row" : "";

        // Base64 Matplotlib ábrák frissítése
        document.getElementById("img-korrelacios-hoterkep").src = adatok.diagramok.korrelacios_hoterkep;
        document.getElementById("img-eloszlas-diagramok").src = adatok.diagramok.eloszlas_diagramok;
        document.getElementById("img-valos-vs-becsult").src = adatok.diagramok.valos_vs_becsult_diagram;
        document.getElementById("img-fontos-tenyezok").src = adatok.diagramok.fontos_tenyezok_diagram;

        // Árbecslés újrafuttatása az újratanított modellekkel
        arbecslesVegrehajtasa(true);
    }

    // 5. Új valós ingatlan hozzáadása (teljes önálló űrlap + átmásolás a becslőből)
    const btnBecslobolMasolas = document.getElementById("btn-becslobol-masolas");
    if (btnBecslobolMasolas) {
        btnBecslobolMasolas.addEventListener("click", () => {
            const becslo = becsloUrlapKiolvasasa();
            document.getElementById("uj_alapterulet_nm").value = becslo.alapterulet_nm;
            document.getElementById("uj_szobaszam").value = becslo.szobaszam;
            document.getElementById("uj_emelet").value = becslo.emelet;
            document.getElementById("uj_epitesi_ev").value = becslo.epitesi_ev;
            document.getElementById("uj_allapot").value = becslo.allapot;
            document.getElementById("uj_futes").value = becslo.futes;
            document.getElementById("uj_elhelyezkedes").value = becslo.elhelyezkedes;
            document.getElementById("uj_erkely").value = becslo.erkely;
            document.getElementById("uj_lift").value = becslo.lift;
            uzenetMegjelenitese("Az árbecslő paraméterei átmásolva az új ingatlan űrlapjára.", true);
        });
    }

    const ujIngatlanForm = document.getElementById("uj-ingatlan-form");
    ujIngatlanForm.addEventListener("submit", async (esemeny) => {
        esemeny.preventDefault();
        const bemenet = ujIngatlanUrlapKiolvasasa();

        try {
            const valasz = await fetch("/uj_ingatlan", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(bemenet),
            });
            const eredmeny = await valasz.json();

            if (!valasz.ok || !eredmeny.sikeres) {
                uzenetMegjelenitese(eredmeny.uzenet || "Hiba az ingatlan mentésekor.", false);
                return;
            }

            dashboardFelulirasa(eredmeny.dashboard_adatok);
            uzenetMegjelenitese(eredmeny.uzenet, true);
        } catch (hiba) {
            uzenetMegjelenitese("Hiba történt az új ingatlan mentése közben.", false);
        }
    });

    // 6. Saját CSV fájl feltöltése
    const csvForm = document.getElementById("csv-feltoltes-form");
    csvForm.addEventListener("submit", async (esemeny) => {
        esemeny.preventDefault();
        const fileInput = document.getElementById("csv_file_input");
        if (!fileInput.files || fileInput.files.length === 0) {
            uzenetMegjelenitese("Kérjük, válasszon ki egy CSV fájlt a feltöltéshez!", false);
            return;
        }

        const formData = new FormData();
        formData.append("csv_file", fileInput.files[0]);

        try {
            const valasz = await fetch("/csv_feltoltes", {
                method: "POST",
                body: formData,
            });
            const eredmeny = await valasz.json();

            if (!valasz.ok || !eredmeny.sikeres) {
                uzenetMegjelenitese(eredmeny.uzenet || "Hiba a CSV feltöltésekor.", false);
                return;
            }

            dashboardFelulirasa(eredmeny.dashboard_adatok);
            uzenetMegjelenitese(eredmeny.uzenet, true);
            csvForm.reset();
        } catch (hiba) {
            uzenetMegjelenitese("Hiba történt a CSV fájl feltöltése során.", false);
        }
    });

    // 7. Alapértelmezett adatállomány visszaállítása
    const btnAlaphelyzet = document.getElementById("btn-alaphelyzet");
    btnAlaphelyzet.addEventListener("click", async () => {
        try {
            const valasz = await fetch("/alaphelyzet", { method: "POST" });
            const eredmeny = await valasz.json();

            if (!valasz.ok || !eredmeny.sikeres) {
                uzenetMegjelenitese("Hiba az alapértelmezett adatállomány visszaállításakor.", false);
                return;
            }

            dashboardFelulirasa(eredmeny.dashboard_adatok);
            uzenetMegjelenitese(eredmeny.uzenet, true);
        } catch (hiba) {
            uzenetMegjelenitese("Hiba történt a visszaállítás során.", false);
        }
    });
});
