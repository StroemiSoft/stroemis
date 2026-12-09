"""Wünsche vom 25.10.2026 (Entwurf entwurf_l2c_wuensche.md, Entscheidungen F1–F4 je Option A):
python tests/test_material_wuensche_2510.py

  W1 Artikelseite: die Norm in einer eigenen Zeile der Stammdaten (nicht mehr hinter Name und Bemerkung).
  W2 Nacharbeit des Bestandsimports: Prüfen und Übernehmen je Produktangabe (Karte, „Übernehmen“ und direkt nach dem
     Zuordnen), „Fehlendes Produkt melden“ für Konten ohne Katalogrecht, Bemerkung der Meldung vorbelegt.
  W3 Bestand: Spalte „Kategorie“ in der Artikelliste des Ordners, Filter nach Kategorie (mit Status und Person
     kombiniert), Zahlen je Gruppe, Sortierung; Filtermenü in der Seitenleiste, „Filter (n)“ über der Liste.
     Seit dem 09.12.2026 in tests/test_mat_bestand.py (Schnittstelle) und test_mat_bestand_browser.py (Filtermenü).
Der Wiki-Import (W4) steht in tests/test_wiki_import.py. Alle Namen, Nummern und Texte sind Platzhalter."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_material_import import aufbau, csv_bytes, offene_zeilen, ok, uebernehmen  # noqa: E402
from test_material_trennung import zeilen  # noqa: E402
from test_material_ueberblick import ohne_post  # noqa: E402

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _js():
    return open(os.path.join(WURZEL, "app/material/static/material.js"), encoding="utf-8").read()


# --- W1 ---------------------------------------------------------------------------------------------------------------

def test_norm_eigene_zeile():
    js = _js()
    artikel = js[js.index("async function artikel()"):js.index("function artikelDialog(a)")]
    assert '${zeile("Produkt", `${nameHtml(p)}${zusatzHtml(p)}`)}' in artikel
    assert '${zeile("Norm", p.norm ? esc(p.norm) : \'<span class="muted">–</span>\')}' in artikel
    assert "· ${esc(p.norm)}" not in artikel
    print("W1 Norm in eigener Zeile bestanden.")


# --- W2 ---------------------------------------------------------------------------------------------------------------

def test_nacharbeit_uebernehmen_je_angabe():
    """„Übernehmen“ an der Karte: prüfen und übernehmen alle offenen Zeilen genau dieser Angabe in diesem Ordner;
    angabe und zeilen zugleich 400, unbekannte Angabe 404, ohne verwalten 403; Journal am Ordner und am Artikel wie
    beim „Erneut prüfen“."""
    with tempfile.TemporaryDirectory() as tmp:
        t = aufbau(tmp)
        app, w = t.app, t.w
        kopf = ["Hersteller", "Modell", "Seriennummer"]
        ok(uebernehmen(w, t.lager, csv_bytes([kopf, ["Testwerk", "HMS Gamma", "UA-0001"],
                                              ["Testwerk", "HMS Gamma", "UA-0002"],
                                              ["Nirgendwerk", "Phantom", "UA-0003"]])), 201)
        offen = offene_zeilen(app, t.lager)
        gamma = offen[0]["offer_key"]
        url = f"/api/material/ordner/{t.lager}/nacharbeit"
        assert ok(w.post(f"{url}/produkt", json={"angabe": gamma, "product_id": t.ids["hms"]}))["gesetzt"] == 2
        # Fehlerfälle
        r = w.post(f"{url}/pruefen", json={"angabe": gamma, "zeilen": "alle"})
        assert r.status_code == 400 and "Produktangabe oder Zeilen" in r.json["error"], r.get_json()
        assert w.post(f"{url}/pruefen", json={}).status_code == 400
        assert w.post(f"{url}/pruefen", json={"angabe": "gibt|es|nicht"}).status_code == 404
        assert w.post(f"{url}/pruefen", json={"angabe": ""}).status_code == 400
        assert t.k["pruefer"].post(f"{url}/pruefen", json={"angabe": gamma}).status_code == 403
        # Prüfen ohne Übernehmen: nur die zwei Zeilen der Angabe.
        r = ok(w.post(f"{url}/pruefen", json={"angabe": gamma}))
        assert r["zahlen"]["zeilen"] == 2 and r["zahlen"]["uebernehmbar"] == 2, r["zahlen"]
        assert len(offene_zeilen(app, t.lager)) == 3
        r = ok(w.post(f"{url}/pruefen", json={"angabe": gamma, "uebernehmen": True}))
        assert [z["status"] for z in r["zeilen"]] == ["angelegt", "angelegt"], r["zeilen"]
        assert [o["id"] for o in offene_zeilen(app, t.lager)] == [offen[2]["id"]]
        aid = r["zeilen"][0]["artikel"]["id"]
        assert zeilen(app, "SELECT COUNT(*) AS n FROM mat_audit WHERE entity = 'item' AND entity_id = ? "
                           "AND action = 'angelegt' AND after_json LIKE '%aus_nacharbeit%'", (aid,))[0]["n"] == 1
        assert zeilen(app, "SELECT COUNT(*) AS n FROM mat_audit WHERE entity = 'folder' AND entity_id = ? "
                           "AND action = 'nacharbeit_uebernommen'", (t.lager,))[0]["n"] == 1
        # Erledigt: dieselbe Angabe hat keine offenen Zeilen mehr.
        assert w.post(f"{url}/pruefen", json={"angabe": gamma}).status_code == 404
    print("W2 Übernehmen je Angabe bestanden.")


def test_meldung_vorbelegt():
    """Die Karte trägt meldung_bemerkung: Satz zum Import und die verschiedenen Bemerkungen der Zeilen (höchstens fünf,
    je höchstens 200 Zeichen) – keine Serien- und Inventarnummern, kein Dateiname. Eine Meldung aus der Nacharbeit
    bleibt eine Produktmeldung („is_set“ und „set_teile“ werden übergangen – Set-Funktion bis Schritt 26)."""
    with tempfile.TemporaryDirectory() as tmp, ohne_post():
        t = aufbau(tmp)
        app, w = t.app, t.w
        kopf = ["Hersteller", "Modell", "Seriennummer", "Inventarnummer", "Bemerkung"]
        lang = "Platzhalter " + "x" * 300
        liste = [kopf] + [["Meldewerk", "Gerät Delta", f"MV-{n:04d}", f"INV-{n}", b] for n, b in enumerate(
            ["Größe M", "Größe M", "Farbe rot", "", lang, "Bem 4", "Bem 5", "Bem 6", "Bem 7"])]
        ok(uebernehmen(w, t.lager, csv_bytes(liste), "Liste Vorname Nachname.csv"), 201)
        imp = offene_zeilen(app, t.lager)[0]["import_id"]
        karte = ok(w.get(f"/api/material/ordner/{t.lager}/nacharbeit"))["gruppen"][0]
        text = karte["meldung_bemerkung"]
        assert text.startswith(f"Aus dem Bestandsimport Nr. {imp}: 9 Artikel warten in der Nacharbeit."), text
        punkte = [z[2:] for z in text.split("\n") if z.startswith("– ")]
        assert punkte[:3] == ["Größe M", "Farbe rot", f"{lang[:199]}…"] and len(punkte) == 5, punkte
        assert all(len(x) <= 200 for x in punkte)
        for verboten in ("MV-0", "INV-", "Vorname", "Nachname", ".csv"):
            assert verboten not in text, verboten
        # Melden mit der Vorbelegung (die Oberfläche schickt sie als note) und mit „is_set“: bleibt ein Produkt.
        r = w.post(f"/api/material/ordner/{t.lager}/nacharbeit/melden",
                   json={"angabe": karte["angabe"], "note": text, "is_set": "1", "set_teile": "Teil A"})
        m = ok(r, 201)["meldung"]
        assert m["note"] == text and "is_set" not in m and not m.get("set_teile"), m
    print("W2 Meldung vorbelegt bestanden.")


def test_nacharbeit_oberflaeche():
    js = _js()
    anfang = js.index("  async function bestandsimport() {")
    block = js[anfang:js.index("\n  }\n", anfang)]
    # Konten ohne Katalogrecht: „Fehlendes Produkt melden“; Material-Verwaltung behält „Im Katalog anlegen“.
    assert "if (!g.produkt && DARF.katalog) knoepfe.push(" in block and "Im Katalog anlegen" in block
    assert 'data-act="na-melden" data-i="${i}">Fehlendes Produkt melden</button>' in block
    assert ">Produkt melden<" not in block
    # „Übernehmen“ an der zugeordneten Karte (grau), öffnet die Prüfung je Angabe.
    assert ('if (g.produkt || g.zugeordnet || (m && m.status === "eingepflegt")) knoepfe.push(`<button type="button" '
            'class="btn secondary small" data-act="na-uebernehmen"') in block
    assert '"na-uebernehmen": (b) => nachpruefen({ angabe: na.gruppen[+b.dataset.i].angabe })' in block
    # Nach dem Zuordnen und nach „Im Katalog anlegen“ direkt die Prüfung (F1), Titel „Zugeordnet – übernehmen?“.
    assert "if (pid) nachpruefen(ziel, r.gesetzt);" in block and "nachpruefen({ angabe: g.angabe }, r.gesetzt);" in block
    assert '"Zugeordnet – übernehmen?"' in block and "„Erneut prüfen“ übernimmt" not in block
    # Meldung vorbelegt mit der Bemerkung der Karte; der Dialog nimmt note, norm, category_id.
    assert "note: g.meldung_bemerkung" in block
    dlg = js[js.index("async function meldungDialog(v, danach)"):js.index("/* --- Rückrufe (Lieferung 4)")]
    assert '${esc(v.note || "")}</textarea>' in dlg and 'value="${esc(v.norm || "")}"' in dlg
    assert "kategorieOptionen(kats, v.category_id || null)" in dlg
    # Knopfregel: in der Nacharbeit weiter nur die zwei roten Knöpfe der Dialoge, keine Piktogramme.
    assert block.count('class="btn"') == 2 and block.count('class="btn mat-knopf-umbruch"') == 1
    print("W2 Oberfläche (statisch) bestanden.")


if __name__ == "__main__":
    test_norm_eigene_zeile()
    test_nacharbeit_uebernehmen_je_angabe()
    test_meldung_vorbelegt()
    test_nacharbeit_oberflaeche()
