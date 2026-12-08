"""Wunsch des Nutzers vom 29.11.2026: „Änderungsantrag soll auch vor der ersten Prüfung durch Prüfer beantragt werden
können“. python tests/test_material_antrag_vor_pruefung.py  oder  pytest tests/test_material_antrag_vor_pruefung.py

Bis dahin gab es Änderungsanträge erst nach der ersten Prüfung. Davor änderte der Materialwart die Stammdaten direkt.
Der Prüfer sah sie im Dialog „Bearbeiten“ nur zum Lesen („Diese Stammdaten ändert der Materialwart.“) und konnte nichts
tun. Jetzt beantragt er vor der ersten Prüfung wie danach: dieselben Felder, dieselben Regeln, entschieden von den
Materialwarten des Ordners. Der Materialwart selbst ändert vor der ersten Prüfung weiter direkt, für ihn gibt es dort
keinen Antrag. Hat der Materialwart inzwischen direkt geändert, lässt sich der Antrag nur noch ablehnen.

Schnittstelle über die Test-Clients (Aufbau aus test_material_antrag.py), Oberfläche statisch und kurz in Chromium (echte
App, Server im Faden; ohne Chromium übersprungen). Alle Namen und Nummern sind Platzhalter."""
import os
import sys
import tempfile

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)
sys.path.insert(0, os.path.join(WURZEL, "tests"))

from test_material_antrag import (ablehnen, aufbau, beantragen, bestaetigen, item, journal, lesen, post,  # noqa: E402
                                  pruefen, zeilen)

MAT = os.path.join(WURZEL, "app/material/static/material.js")


def test_vor_der_ersten_pruefung():
    with post() as mails, tempfile.TemporaryDirectory() as tmp:
        t = aufbau(tmp)
        neu = t.neu1                                   # Karabiner, ungeprüft, SN AN-NEU, ohne Herstelldatum
        assert not lesen(t.p, neu)["stammdaten_fest"]
        # Wer darf: der Prüfer ja; der Materialwart nicht (er ändert direkt); die Führungskraft nicht.
        assert lesen(t.p, neu)["darf_antrag"] is True
        assert lesen(t.w, neu)["darf_antrag"] is False and lesen(t.f, neu)["darf_antrag"] is False
        r = beantragen(t.w, neu, serial_no="AN-NEU-W")
        assert r.status_code == 409 and "noch nicht geprüft" in r.json["error"], r.get_json()
        assert beantragen(t.f, neu, serial_no="AN-NEU-F").status_code == 403
        # Der Prüfer beantragt Seriennummer und Herstelldatum; die Mail sagt, dass der Artikel ungeprüft ist.
        r = beantragen(t.p, neu, serial_no="AN-NEU-2", manufactured_on="2024-02", begruendung="Platzhalter: Etikett")
        assert r.status_code == 201, r.get_json()
        kid = r.json["antrag"]["id"]
        assert [m[0] for m in mails] == ["wart@example.org"], mails
        assert "beantragt eine Änderung an den Stammdaten (der Artikel ist noch nicht geprüft):" in mails[0][2], mails[0][2]
        assert "seit der ersten Prüfung" not in mails[0][2]
        a = lesen(t.p, neu)
        assert a["antrag_offen"] and a["darf_antrag"] is False and a["antraege"][0]["inhalt"]
        # Bestätigt: Die Werte stehen am Artikel, jede Zeile ist angewendet, das Journal nennt den Antrag.
        assert bestaetigen(t.w, kid).status_code == 200
        x = item(t.app, neu)
        assert (x["serial_no"], x["manufactured_on"]) == ("AN-NEU-2", "2024-02"), x
        assert all(z["applied_at"] for z in zeilen(t.app, "SELECT applied_at FROM mat_item_change WHERE id = ? OR group_id = ?",
                                                    (kid, kid)))
        assert journal(t.app, neu, "antrag_bestaetigt")[-1]["nachher"]["antrag"] == kid
        assert lesen(t.p, neu)["darf_antrag"] is True and not lesen(t.p, neu)["stammdaten_fest"]
        # Auch das Produkt (vor der ersten Prüfung im Antragsdialog wie danach).
        r = beantragen(t.p, neu, product_id=t.sonst)
        assert r.status_code == 201, r.get_json()
        assert bestaetigen(t.w, r.json["antrag"]["id"]).status_code == 200
        assert item(t.app, neu)["product_id"] == t.sonst
        # Ändert der Materialwart inzwischen direkt, lässt sich der Antrag nur noch ablehnen.
        kid = beantragen(t.p, neu, serial_no="AN-NEU-3").json["antrag"]["id"]
        r = t.w.put(f"/api/material/artikel/{neu}", json={"serial_no": "AN-NEU-4"})
        assert r.status_code == 200, r.get_json()
        r = bestaetigen(t.w, kid)
        assert r.status_code == 409, r.get_json()
        assert ablehnen(t.w, kid, antwort="Platzhalter: schon geändert").status_code == 200
        assert item(t.app, neu)["serial_no"] == "AN-NEU-4"
        # Nach der ersten Prüfung beantragt auch der Materialwart (wie bisher).
        pruefen(t.p, neu)
        assert lesen(t.w, neu)["darf_antrag"] is True and lesen(t.p, neu)["darf_antrag"] is True
    print("Antrag vor der ersten Prüfung bestanden.")


def test_statisch():
    with open(MAT, encoding="utf-8") as fh:
        js = fh.read()
    dlg = js[js.index("function artikelDialog(a)"):js.index("/* --- Änderungsanträge")]
    # Im Dialog „Bearbeiten“ steht „Änderung beantragen“ auch beim Prüfer vor der ersten Prüfung (nurDirekt).
    assert '${fest || nurDirekt ? `${offen.map(antragOffenHtml).join("")}' in dlg
    assert '"Diese Stammdaten ändert der Materialwart – stimmt etwas nicht, beantrage die Änderung."' in dlg
    antrag = js[js.index("  function antragDialog(a) {"):js.index("  function antragDialog(a) {") + 4000]
    assert '"Der Artikel ist noch nicht geprüft – seine Stammdaten ändert der Materialwart. "' in antrag
    print("Oberfläche statisch bestanden.")


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("übersprungen – kein Chromium")
        return
    from test_material import freigeben, katalog_grund, neuer_artikel
    with Umgebung() as u:
        ids = katalog_grund(u.adm)
        gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
        freigeben(u.adm, gid, u.ids["pruefer"], "lesen")
        freigeben(u.adm, gid, u.ids["pruefer"], "pruefen")
        iid = neuer_artikel(u.adm, ids["hms"], gid, serial_no="PH-VOR")["id"]
        s = u.seite("pruefer", 1280, 900, angebot=False)
        try:
            s.oeffnen(f"/materialablage/artikel/{iid}", warten=1.0)
            s.js("[...document.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Nicht jetzt')?.click()")
            assert s.warte("!!document.querySelector('[data-act=\"antrag\"]')", sek=15), "„Änderung beantragen“ fehlt"
            assert s.klick('[data-act="antrag"]') is None
            assert s.warte("!!document.querySelector('dialog[open] #aa-sn')", sek=10)
            assert s.js("document.querySelector('dialog[open] .help').textContent").startswith("Der Artikel ist noch nicht geprüft")
            s.js("(() => { const f = document.getElementById('aa-sn'); f.value = 'PH-VOR-2'; f.dispatchEvent(new Event('input', { bubbles: true })); })()")
            s.js("(() => { const f = document.getElementById('aa-grund'); f.value = 'Platzhalter'; f.dispatchEvent(new Event('input', { bubbles: true })); })()")
            assert s.klick("#aa-ok") is None
            assert s.warte("!document.querySelector('dialog[open]')", sek=10), s.js("document.querySelector('dialog[open]')?.innerText")
            antrag = u.sql("SELECT field, old_value, new_value, status FROM mat_item_change WHERE item_id = ?", (iid,))
            assert antrag == [{"field": "serial_no", "old_value": "PH-VOR", "new_value": "PH-VOR-2", "status": "offen"}], antrag
            # Danach im Dialog „Bearbeiten“: der offene Antrag als Hinweis, kein zweiter Knopf.
            assert s.warte("!document.querySelector('[data-act=\"antrag\"]')", sek=10)
            fehler = [f for f in s.b.fehler() if "favicon" not in f]
            assert not fehler, fehler
        finally:
            s.schliessen()
    print("Antrag vor der ersten Prüfung im Browser bestanden.")


if __name__ == "__main__":
    test_vor_der_ersten_pruefung()
    test_statisch()
    test_browser()
    print("ok")
