"""Änderungsanträge im Browser – Artikelseite, Dialoge, Antragsliste und Blase:  python tests/test_mat_antrag_browser.py  oder  pytest …

Die Abläufe der Funktion „antrag“ in der echten App (Server im Faden, tests/einfuehrung_browser.Umgebung) in Chromium bei
1280×900 (Maus) – ohne Chromium „übersprungen“ mit rc 0. Ein Server, ein Chromium; die Rollen wechseln per Cookie. Was
früher als Quelltext von material.js, material.css, admin.js und der Vorlage des Sammelprotokolls geprüft wurde
(test_material_antrag, test_material_antrag_zustaendig, test_material_antrag_nachbesserung,
test_material_antrag_vor_pruefung), steht hier als Verhalten (Grundsatz 3 des Plans „Tests der Materialablage nach
Funktion umbauen“); die Schnittstelle prüft test_mat_antrag.py.

  1. Prüfer vor der ersten Prüfung (Wunsch vom 29.11.2026): „Bearbeiten“ nur zum Lesen mit „Änderung beantragen“, der
     Antragsdialog sagt, dass der Artikel noch nicht geprüft ist; senden, danach kein zweiter Knopf.
  2. Materialwart nach der ersten Prüfung: Knopf im Kopf „Stammdaten“, Dialog „Bearbeiten“ schreibgeschützt mit grauem
     „Änderung beantragen“, Antragsdialog mit allen Feldern, anderem Produkt und seinen Folgen, Begründung Pflicht, EIN
     roter Knopf; danach „Offene Änderungsanträge“ oben in der rechten Spalte, zurückziehen aus Dialog und Seite.
  3. Liste „Änderungsanträge“ (Bestand): Blase am Knopf, Hinweis auf der Übersicht, Karten nur mit grauen Knöpfen,
     Rückfragen „Bestätigen“ (ein roter Hauptknopf, Rückruf-Hinweis) und „Ablehnen“ (endgültig), Zurückziehen, Filter
     „erledigt“ mit Marken; das Journal des Artikels benennt die Anträge; Produktmeldungen ohne Anträge.
  4. Ordner ohne Materialwart: Rückmeldung nennt die Material-Verwaltung, die Karte sagt, was sie tun kann.
  5. Konto löschen (Leitstelle): Die Folgen nennen die Änderungsanträge, die den Namen behalten.
  6. Erinnerungen und Mailversand auf der Übersicht (Funktion „erinnerung“, Schnittstelle in test_mat_erinnerung.py): der
     Probelauf-Dialog (Zeile je Mail mit „eigene Freigabe“, ein Knopf, Kästchen „DEMO-Bestand einbeziehen“ nur bei
     ausgelassenem DEMO, Umschalten lädt mit ?demo=1 neu und behält den Fokus, öffnet einen inzwischen geschlossenen
     Dialog nicht wieder) und der Kasten „Mailversand“ (vier Spalten, Fehler vor der Antwort des Mailservers, „Weitere
     anzeigen“, Fokus nach „Erledigt“, „Alle erledigt“ mit Rückfrage und EINEM roten Knopf, Karten bis 800 px
     Inhaltsbreite). Ersetzt die Quelltext-Vergleiche aus test_material_erinnerung (test_demo_probelauf, test_inhaber)
     und test_material_mailprotokoll (test_oberflaeche_kasten).
Alle Namen und Nummern sind Platzhalter."""
import json
import os
import sys
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mat_welt import (API, H, antrag_pruefen, beantragen, freigeben, katalog_grund, konto_mit_namen, konto_ref,  # noqa: E402
                      mailfehler_einfuegen, mails, neuer_artikel, ohne_trigger, ordner, pruef_formulare,
                      unterschrift_hinterlegen, zustand)
from test_mat_bestand_browser import alle_zu, da, rechteck, text, tippe, vorbereiten  # noqa: E402


# --- Hilfen -------------------------------------------------------------------------------------------------------------

def als(u, s, rolle):
    """Dieselbe Seite unter einem anderen Konto (Cookie) – kein zweites Chromium."""
    from einfuehrung_browser import PASSWORT, mail, treiber
    # Erst eine leere Seite: Flask erneuert das Sitzungs-Cookie mit jeder Antwort (PERMANENT_SESSION_LIFETIME) – eine späte
    # Antwort der vorigen Seite setzte sonst das alte Konto zurück (unter Last rot am 09.12.2026: Prüfseite als
    # Material-Verwaltung statt als Prüfer).
    s.b.oeffnen("about:blank", warten=0)
    if rolle == "admin":
        s.b.cookie("session", treiber().anmelden(u.basis, "admin@example.org", "geheim123"))
    else:
        s.b.cookie("session", treiber().anmelden(u.basis, mail(rolle), PASSWORT))


def client(u, rolle):
    from einfuehrung_browser import PASSWORT, mail
    return u._anmelden(mail(rolle), PASSWORT)


def oben(s):
    """Der oberste offene Dialog als Selektor-Wurzel: sein Text, die Klassen seiner Knöpfe (ohne Textknöpfe) und die
    Kennungen der Knöpfe mit roter Hauptfarbe (class „btn“ ohne secondary)."""
    return s.js("""(() => { const d = [...document.querySelectorAll('dialog[open]')].pop(); if (!d) return null;
      const k = [...d.querySelectorAll('button.btn, a.btn')];
      return { text: d.textContent.replace(/\\s+/g, ' ').trim(), knoepfe: k.map((b) => [b.id, b.className, b.textContent.trim()]),
               haupt: k.filter((b) => !b.classList.contains('secondary') && !b.classList.contains('danger')).map((b) => b.id),
               ghost: d.querySelectorAll('.btn.ghost').length }; })()""")


def antrag_status(u, aid):
    return u.sql("SELECT status FROM mat_item_change WHERE id = ?", (aid,))[0]["status"]


def offener_antrag(u, iid):
    z = u.sql("SELECT id FROM mat_item_change WHERE item_id = ? AND status = 'offen' AND group_id IS NULL", (iid,))
    return z[0]["id"] if z else None


def toast(s):
    return da(s, "document.querySelector('#toast') && document.querySelector('#toast').textContent.trim()", 10) and \
        text(s, "#toast")


def anfragen_netz(s, teil):
    """URLs der Anfragen, die das Chromium seit dem letzten Sammeln geschickt hat und die teil enthalten."""
    s.sammeln()
    return [url for url, _typ, _dok in s.anfragen if teil in url]


def warten_auf_karten(s):
    assert da(s, "document.querySelector('h1') && document.querySelector('h1').textContent.includes('Änderungsanträge') "
                 "&& document.querySelector('.mat-filter')", 15), "Liste „Änderungsanträge“ lädt nicht"


# --- Aufbau ---------------------------------------------------------------------------------------------------------------

def aufbauen(u):
    """„Übung Gliederung“ (aus der Umgebung, der Materialwart verwaltet) › Platzhalter Lager mit Karabinern und einem
    Gurt; die Prüferin liest und prüft dort. Die Material-Verwaltung verwaltet die Gliederung auch (sie entscheidet dann
    mit). „Platzhalter Ohne“: eine zweite Gliederung ohne Materialwart, die Prüferin liest und prüft dort.
    Artikel: neu (ungeprüft), fest (geprüft), gurt (textil, geprüft), rr (geprüft, ein Rückruf nennt seine Nummer, ein
    zweiter die neue), anders (geprüft), wart (geprüft), ohne (in „Platzhalter Ohne“, geprüft)."""
    ids = katalog_grund(u.adm)
    pruef_formulare(u.adm, ids)
    unterschrift_hinterlegen(u.app, u.ids["pruefer"])
    p = client(u, "pruefer")
    d = {"ids": ids, "p": p}
    gid = u.sql("SELECT id FROM mat_folder WHERE name = 'Übung Gliederung'")[0]["id"]
    for recht in ("lesen", "pruefen"):
        freigeben(u.adm, gid, u.ids["pruefer"], recht)
    freigeben(u.adm, gid, u.ids["matverwaltung"], "verwalten")
    d["lager"] = lager = ordner(u.adm, gid, "Platzhalter Lager")
    r = u.adm.post(f"{API}/produkte", json={"category_id": ids["karabiner"], "manufacturer": "Testwerk",
                                            "model": "HMS Platzhalter", "article_no": "HP-1",
                                            "material_kind": "metall_hardware", "interval_months": 12})
    assert r.status_code == 201, r.get_json()
    d["hms2"] = r.json["produkt"]["id"]
    for name, produkt, sn, herst in (("neu", "hms", "PH-NEU", None), ("fest", "hms", "PH-FEST", "2024-03"),
                                     ("gurt", "gurt", "PH-GURT", "2024-01"), ("rr", "hms", "PH-RR", "2024-02"),
                                     ("anders", "hms", "PH-ANDERS", "2024-02"), ("wart", "hms", "PH-WART", "2024-02")):
        d[name] = neuer_artikel(u.adm, ids[produkt], lager, serial_no=sn,
                                **({"manufactured_on": herst} if herst else {}))["id"]
        if name != "neu":
            antrag_pruefen(p, d[name], gurt=produkt == "gurt")
    ohne_gl = u.adm.post(f"{API}/ordner", json={"name": "Platzhalter Ohne", "kind": "gliederung"}).json["ordner"]["id"]
    for recht in ("lesen", "pruefen"):
        freigeben(u.adm, ohne_gl, u.ids["pruefer"], recht)
    d["ohne"] = neuer_artikel(u.adm, ids["hms"], ordner(u.adm, ohne_gl, "Platzhalter Kiste"), serial_no="PH-OHNE",
                              manufactured_on="2024-02")["id"]
    antrag_pruefen(p, d["ohne"])
    for titel, serien in (("Platzhalter-Rückruf alt", "PH-RR\nPH-ANDERES"), ("Platzhalter-Rückruf neu", "PH-RR-NEU")):
        r = u.adm.post(f"{API}/produkte/{ids['hms']}/rueckrufe", headers=H,
                       json={"title": titel, "serials": serien, "mail": False})
        assert r.status_code == 201, r.get_json()
    return d


# --- 1. Prüfer vor der ersten Prüfung ---------------------------------------------------------------------------------------

def vor_der_pruefung(u, d, s):
    # Herkunft: test_material_antrag_vor_pruefung.py::test_browser und ::test_statisch (Wunsch vom 29.11.2026);
    # test_material_antrag.py::test_oberflaeche_statisch („Bearbeiten“ auch für Prüfer, darfDirekt).
    als(u, s, "pruefer")
    vorbereiten(s, f"/materialablage/artikel/{d['neu']}", '[data-act="bearbeiten"]')
    # „Bearbeiten“: die Stammdaten nur zum Lesen, mit dem Satz und dem grauen „Änderung beantragen“ darunter.
    tippe(s, '[data-act="bearbeiten"]')
    assert da(s, "document.querySelector('dialog[open] #ad-ok')"), "Dialog „Bearbeiten“"
    assert s.js("document.querySelector('dialog[open] #ad-sn').readOnly") is True
    assert text(s, "dialog[open] .mat-festblock + .help") == \
        "Diese Stammdaten ändert der Materialwart – stimmt etwas nicht, beantrage die Änderung."
    assert s.js("document.querySelector('dialog[open] #ad-antrag').className") == "btn secondary small"
    alle_zu(s)
    # Antragsdialog über den Knopf im Kopf „Stammdaten“.
    tippe(s, '[data-act="antrag"]')
    assert da(s, "document.querySelector('dialog[open] #aa-sn')"), "Antragsdialog"
    assert text(s, "dialog[open] .help").startswith("Der Artikel ist noch nicht geprüft – seine Stammdaten ändert der "
                                                    "Materialwart. Ändere, was nicht stimmt"), text(s, "dialog[open] .help")
    s.js("(() => { const f = document.getElementById('aa-sn'); f.value = 'PH-NEU-2'; })()")
    assert not s.tippen("#aa-grund", "Platzhalter: Etikett")
    tippe(s, "#aa-ok")
    assert da(s, "!document.querySelector('dialog[open]')", 10), s.js("document.querySelector('dialog[open]')?.innerText")
    z = u.sql("SELECT field, old_value, new_value, status FROM mat_item_change WHERE item_id = ?", (d["neu"],))
    assert [dict(x) for x in z] == [{"field": "serial_no", "old_value": "PH-NEU", "new_value": "PH-NEU-2",
                                     "status": "offen"}], z
    # Danach: der offene Antrag als Hinweis, kein zweiter Knopf.
    assert da(s, "!document.querySelector('[data-act=\"antrag\"]') && document.querySelector('.mat-antrag-offen')", 10)


# --- 2. Materialwart nach der ersten Prüfung -----------------------------------------------------------------------------

def nach_der_pruefung(u, d, s):
    als(u, s, "materialwart")
    # Ersetzt (Grundsatz 3): test_material_antrag.py::test_oberflaeche_statisch – „Änderung beantragen“ rechts neben der
    # Überschrift „Stammdaten“ (Nachtrag 5, gemeinsamer Abschnittskopf), grau.
    vorbereiten(s, f"/materialablage/artikel/{d['fest']}", '[data-act="antrag"]')
    h2, knopf = rechteck(s, ".mat-spalten .abschnittskopf h2"), rechteck(s, '.abschnittskopf [data-act="antrag"]')
    assert text(s, ".mat-spalten .abschnittskopf h2") == "Stammdaten"
    assert knopf["l"] > h2["r"] and knopf["t"] < h2["b"] and knopf["b"] > h2["t"], (h2, knopf)
    assert s.js("document.querySelector('[data-act=\"antrag\"]').className") == "btn secondary small"
    assert text(s, '[data-act="antrag"]') == "Änderung beantragen"

    # Ersetzt: test_material_antrag.py::test_oberflaeche_statisch, test_material_antrag_zustaendig.py::
    # test_oberflaeche_statisch – „Bearbeiten“ nach der ersten Prüfung: schreibgeschützt mit dem Satz, kein Nachtragen,
    # graues „Änderung beantragen“, EIN roter Knopf „Speichern“.
    tippe(s, '[data-act="bearbeiten"]')
    assert da(s, "document.querySelector('dialog[open] #ad-ok')"), "Dialog „Bearbeiten“"
    o = oben(s)
    assert "Seit der ersten Prüfung fest – Teil des Prüfnachweises." in o["text"] and "nachtragen" not in o["text"], o
    assert o["haupt"] == ["ad-ok"] and ["ad-antrag", "btn secondary small", "Änderung beantragen"] in o["knoepfe"], o
    assert text(s, "dialog[open] #ad-ok") == "Speichern" and not o["ghost"]

    # Ersetzt: Antragsdialog (test_material_antrag.py::test_oberflaeche_statisch, ::test_oberflaeche_17,
    # test_material_antrag_zustaendig.py::test_oberflaeche_statisch) – alle Felder mit den heutigen Werten, Begründung
    # Pflicht, kein „Herstelldatum entfernen“, EIN roter Knopf „Antrag senden“; Lebensende nur bei textil.
    tippe(s, "dialog[open] #ad-antrag")
    assert da(s, "document.querySelector('dialog[open] #aa-ok')"), "Antragsdialog"
    o = oben(s)
    assert o["haupt"] == ["aa-ok"] and text(s, "dialog[open] #aa-ok") == "Antrag senden", o
    for feld in ("aa-sn", "aa-herst", "aa-kauf", "aa-erst", "aa-int", "aa-grund", "aa-anders"):
        assert s.js(f"!!document.querySelector('dialog[open] #{feld}')"), feld
    assert s.js("document.querySelector('dialog[open] #aa-sn').value") == "PH-FEST"
    assert s.js("document.querySelector('dialog[open] #aa-ende-feld').hidden") is True
    assert text(s, "dialog[open] label[for=aa-grund]") == "Begründung (Pflicht)"
    assert "Herstelldatum entfernen" not in o["text"] and not s.js("document.querySelector('#aa-entfernen')")
    assert o["text"].startswith("Änderung beantragen") and "Seit der ersten Prüfung stehen die Stammdaten fest." in o["text"]
    # Anderes Produkt: Suche, Wahl, Folgen; zurück zum bisherigen.
    tippe(s, "dialog[open] #aa-anders")
    assert not s.tippen("#aa-q", "HMS Platzhalter")
    assert da(s, "document.querySelector('#aa-treffer button.mat-treffer-wahl')", 10), "Treffer"
    tippe(s, "#aa-treffer button.mat-treffer-wahl")
    assert da(s, "!document.querySelector('#aa-folgen').hidden", 5), "Folgen"
    folgen = text(s, "#aa-folgen")
    assert folgen.startswith("Neues Produkt: Testwerk HMS Platzhalter") and "Nach der Bestätigung:" in folgen, folgen
    assert s.js("document.querySelectorAll('#aa-folgen li').length") >= 1, folgen
    tippe(s, "#aa-zurueck")
    assert s.js("document.querySelector('#aa-folgen').hidden") is True
    # Ohne Begründung: Fehler am Feld, keine Anfrage.
    vorher = len(u.protokoll)
    s.js("(() => { const f = document.getElementById('aa-sn'); f.value = 'PH-FEST-2'; })()")
    tippe(s, "#aa-ok")
    assert da(s, "document.querySelector('dialog[open] #aa-grund').getAttribute('aria-invalid') === 'true'", 5), "Fehler"
    assert "Bitte begründe die Änderung." in oben(s)["text"]
    assert not [p for m, p, _ in u.protokoll[vorher:] if m == "POST"], u.protokoll[vorher:]
    assert not s.tippen("#aa-grund", "Platzhalter: Etikett anders abgelesen")
    tippe(s, "#aa-ok")
    assert da(s, "!document.querySelector('dialog[open]')", 10), oben(s)
    assert [p for m, p, _ in u.protokoll[vorher:] if m == "POST"] == [f"{API}/artikel/{d['fest']}/antrag"]
    assert toast(s).startswith("Antrag gesendet"), text(s, "#toast")
    aid = offener_antrag(u, d["fest"])
    assert aid

    # Ersetzt: test_material_antrag.py::test_oberflaeche_17 und ::test_oberflaeche_statisch – „Offene Änderungsanträge“
    # als eigener Abschnitt am Anfang der rechten Spalte, vor „QR-Code und NFC“ und den Herstellerdokumenten, nicht
    # unter den Stammdaten (Wunsch vom 22.10.2026, Lesefolge = DOM-Folge, keine order-Regel); „Änderung beantragen“
    # verschwindet; der Hinweis nennt, worauf er wartet, mit „Entscheiden“ und dem grauen „Antrag zurückziehen“.
    assert da(s, "document.querySelector('.mat-antraege-offen')", 10), "Abschnitt „Offene Änderungsanträge“"
    assert s.js("document.querySelector('.mat-spalte').firstElementChild.classList.contains('mat-antraege-offen')")
    assert s.js("!document.querySelector('.mat-spalten > section .mat-antrag-offen')")
    stamm, offen = rechteck(s, ".mat-spalten > section"), rechteck(s, ".mat-antraege-offen")
    qr = rechteck(s, ".mat-spalte h2:nth-of-type(1)")
    assert offen["l"] > stamm["r"] and offen["t"] <= stamm["t"] + 2, (stamm, offen)
    lage = s.js("""[...document.querySelectorAll('.mat-spalte h2')].map((h) => [h.textContent.trim(),
                   Math.round(h.getBoundingClientRect().top)])""")
    namen = [x[0] for x in lage]
    assert namen[0] == "Offene Änderungsanträge" and namen[1].startswith("QR-Code und NFC") and \
        namen[2] == "Herstellerdokumente", lage
    assert [x[1] for x in lage] == sorted(x[1] for x in lage), lage
    assert s.js("getComputedStyle(document.querySelector('.mat-spalte')).minWidth") == "0px"
    assert s.js("[...document.querySelector('.mat-spalten').children].every((e) => getComputedStyle(e).order === '0')")
    assert qr and not s.js("document.querySelector('[data-act=\"antrag\"]')")
    # Ersetzt: test_material_antrag_zustaendig.py::test_oberflaeche_statisch – entschieden wird auf der Liste, nicht am
    # Artikel; der alte Satz „… eine Abweichung beantragst du“ steht nirgends mehr.
    assert not s.js("document.querySelector('[data-act=\"entscheiden\"]')")
    assert "eine Abweichung beantragst du" not in s.js("document.body.textContent")
    hinweis = text(s, ".mat-antrag-offen")
    assert "wartet auf einen Materialwart des Ordners" in hinweis and "Material-Verwaltung bestätigt" not in hinweis, hinweis
    assert "Seriennummer: PH-FEST → PH-FEST-2" in hinweis, hinweis
    assert s.js("[...document.querySelectorAll('.mat-antrag-offen .btn-row > *')].map((b) => [b.tagName, b.className, "
                "b.textContent.trim(), b.getAttribute('href')])") == [
        ["A", "btn secondary small", "Entscheiden", "/materialablage/bestand/antraege"],
        ["BUTTON", "btn secondary small", "Antrag zurückziehen", None]]
    assert s.js("getComputedStyle(document.querySelector('.mat-antrag-offen .btn-row')).marginTop") == "6px"
    assert float(s.js("parseFloat(getComputedStyle(document.querySelector('.mat-antrag-offen .mat-antrag-aenderungen'))"
                      ".paddingLeft)")) > 10

    # Ersetzt: test_material_antrag.py::test_oberflaeche_17 – zurückziehen im Dialog „Bearbeiten“: Rückfrage (nicht
    # endgültig), danach schließt der Dialog und die Seite zeichnet neu.
    tippe(s, '[data-act="bearbeiten"]')
    assert da(s, "document.querySelector('dialog[open] [data-act=\"antrag-zurueck\"]')"), "„Antrag zurückziehen“ im Dialog"
    assert "wartet auf einen Materialwart des Ordners" in text(s, "dialog[open] .mat-antrag-offen")
    tippe(s, 'dialog[open] [data-act="antrag-zurueck"]')
    assert da(s, "document.querySelector('dialog[open] #c-ok')", 10), "Rückfrage"
    r = oben(s)
    assert "Deinen Antrag (Seriennummer) zurückziehen?" in r["text"], r
    assert text(s, "dialog[open] #c-ok") == "Zurückziehen" and "danger" not in s.js(
        "document.querySelector('dialog[open] #c-ok').className")
    tippe(s, "dialog[open] #c-ok")
    assert da(s, "!document.querySelector('dialog[open]') && document.querySelector('[data-act=\"antrag\"]')", 10), oben(s)
    assert antrag_status(u, aid) == "zurueckgezogen"
    # Und auf der Seite: neu beantragt (Schnittstelle), dort zurückziehen.
    w = client(u, "materialwart")
    aid = beantragen(w, d["fest"], purchased_on="2024-04").json["antrag"]["id"]
    vorbereiten(s, f"/materialablage/artikel/{d['fest']}", '.mat-antrag-offen [data-act="antrag-zurueck"]')
    tippe(s, '.mat-antrag-offen [data-act="antrag-zurueck"]')
    assert da(s, "document.querySelector('dialog[open] #c-ok')", 10), "Rückfrage"
    tippe(s, "dialog[open] #c-ok")
    assert da(s, "!document.querySelector('.mat-antraege-offen') && document.querySelector('[data-act=\"antrag\"]')", 10)
    assert antrag_status(u, aid) == "zurueckgezogen"
    # Ersetzt: test_material_antrag.py::test_oberflaeche_pruefung – ein laufender Rückruf mit Nummernliste trifft den
    # Artikel; der Antragsdialog sagt, dass er ihn nach einer neuen Nummer nicht mehr trifft (Befund 4 vom 21.10.2026).
    vorbereiten(s, f"/materialablage/artikel/{d['rr']}", '[data-act="antrag"]')
    tippe(s, '[data-act="antrag"]')
    assert da(s, "document.querySelector('dialog[open] #aa-sn')"), "Antragsdialog"
    hinweis = text(s, "dialog[open] p.notice")
    assert hinweis.startswith("Artikel ist von Rückruf „Platzhalter-Rückruf alt“ betroffen – nach einer Änderung der "
                              "Seriennummer trifft der Rückruf ihn nicht mehr"), hinweis
    assert "Platzhalter-Rückruf neu" not in hinweis and oben(s)["haupt"] == ["aa-ok"]
    alle_zu(s)
    # Textil: Lebensende mit Hilfe – vorziehen oder nach hinten bis zur Rechnung (Wunsch vom 25.10.2026).
    vorbereiten(s, f"/materialablage/artikel/{d['gurt']}", '[data-act="antrag"]')
    tippe(s, '[data-act="antrag"]')
    assert da(s, "document.querySelector('dialog[open] #aa-ende')"), "Lebensende"
    assert s.js("document.querySelector('dialog[open] #aa-ende-feld').hidden") is False
    hilfe = text(s, "#aa-ende-hilfe")
    berechnet = w.get(f"{API}/artikel/{d['gurt']}").json["artikel"]["lebensdauer"]["berechnet"]
    j, m, t = berechnet[:10].split("-")
    assert hilfe == f"Vorziehen oder wieder nach hinten – höchstens bis {t}.{m}.{j} (Rechnung aus Nutzung und " \
        "Herstellerangabe).", hilfe
    assert "nur vorziehen" not in oben(s)["text"]
    alle_zu(s)


# --- 3. Liste „Änderungsanträge“ ---------------------------------------------------------------------------------------------

def liste(u, d, s):
    p, w, mv = d["p"], client(u, "materialwart"), client(u, "matverwaltung")
    a_fest = beantragen(p, d["fest"], serial_no="PH-FEST-3", begruendung="Platzhalter fest").json["antrag"]["id"]
    a_rr = beantragen(p, d["rr"], serial_no="PH-RR-NEU", begruendung="Platzhalter Rückruf").json["antrag"]["id"]
    a_wart = beantragen(w, d["wart"], purchased_on="2024-05", begruendung="Platzhalter eigen").json["antrag"]["id"]
    a_anders = beantragen(p, d["anders"], serial_no="PH-ANDERS-2").json["antrag"]["id"]
    ohne_trigger(u.app, "UPDATE mat_item SET serial_no = 'PH-ANDERS-X' WHERE id = ?", (d["anders"],))
    als(u, s, "materialwart")

    # Ersetzt: test_material_antrag_zustaendig.py::test_oberflaeche_statisch, test_material_antrag.py::
    # test_oberflaeche_statisch, test_material_antrag_nachbesserung.py::test_oberflaeche_statisch – Knopf
    # „Änderungsanträge“ im Bestand (grau) mit Blase: die zu entscheidenden, geholt nur als Zahl (?nur_zahl=1).
    s.sammeln()
    s.anfragen.clear()
    vorbereiten(s, "/materialablage/bestand", "#bst-antraege")
    assert da(s, "!document.querySelector('#bst-antraege').hidden", 10), "Blase"
    blase = [text(s, "#bst-antraege"), s.js("document.querySelector('#bst-antraege').title")]
    assert blase == ["5", "5 offene Änderungsanträge zu entscheiden"], blase
    knopf = s.js("(() => { const a = document.querySelector('#bst-antraege').closest('a'); "
                 "return [a.className, a.getAttribute('href'), a.firstChild.textContent.trim()]; })()")
    assert knopf == ["btn secondary mat-mit-zahl", "/materialablage/bestand/antraege", "Änderungsanträge"], knopf
    zahl = anfragen_netz(s, "/api/material/antraege")
    assert zahl and all(x.endswith("/api/material/antraege?nur_zahl=1") for x in zahl), zahl
    # Übersicht: Hinweis mit Link auf die Liste.
    vorbereiten(s, "/materialablage", "main h1")
    assert da(s, "document.querySelector('p.notice a[href=\"/materialablage/bestand/antraege\"]')", 10), "Hinweis"
    assert text(s, 'p.notice a[href="/materialablage/bestand/antraege"]') == "5 offene Änderungsanträge"

    # Ersetzt: die Liste (test_material_antrag.py::test_oberflaeche_statisch, ::test_oberflaeche_pruefung, ::
    # test_oberflaeche_17, test_material_antrag_zustaendig.py::test_oberflaeche_statisch) – Reiter „Bestand“ markiert,
    # „Bestand“ zurück, Filter mit Zahl, je Antrag eine Karte nur mit grauen Knöpfen; „Bestätigen“ nur, wenn es geht.
    vorbereiten(s, "/materialablage/bestand/antraege", ".mat-filter")
    warten_auf_karten(s)
    assert s.js("document.querySelector('.mat-nav a.aktiv').dataset.nav") == "bestand"
    assert s.js("(() => { const a = document.querySelector('.page-head a.btn'); return [a.className, "
                "a.getAttribute('href'), a.textContent.trim()]; })()") == ["btn secondary", "/materialablage/bestand", "Bestand"]
    assert text(s, ".mat-filter button.sel") == "offen (5 zu entscheiden)", text(s, ".mat-filter button.sel")
    karten = s.js("""[...document.querySelectorAll('article.mat-antrag')].map((k) => ({
        nr: +k.querySelector('[data-id]')?.dataset.id || null, text: k.textContent.replace(/\\s+/g, ' ').trim(),
        knoepfe: [...k.querySelectorAll('.btn')].map((b) => [b.dataset.act, b.className]) }))""")
    assert len(karten) == 5, karten
    for k in karten:
        assert all(c == "btn secondary small" for _a, c in k["knoepfe"]), k
    je = {k["nr"]: k for k in karten}
    assert [a for a, _ in je[a_fest]["knoepfe"]] == ["bestaetigen", "antrag-ablehnen"], je[a_fest]
    assert [a for a, _ in je[a_wart]["knoepfe"]] == ["bestaetigen", "antrag-ablehnen", "antrag-zurueck"], je[a_wart]
    assert "dein eigener Antrag" in je[a_wart]["text"]
    assert [a for a, _ in je[a_anders]["knoepfe"]] == ["antrag-ablehnen"], je[a_anders]
    assert "Der Artikel trägt inzwischen nicht mehr alle alten Werte – der Antrag lässt sich nur noch ablehnen." in \
        je[a_anders]["text"] and "(am Artikel inzwischen anders)" in je[a_anders]["text"]
    rr = je[a_rr]["text"]
    assert "Artikel ist von Rückruf „Platzhalter-Rückruf alt“ betroffen – nach der Änderung trifft der Rückruf ihn " \
           "nicht mehr." in rr and "Nach der Änderung trifft ihn der laufende Rückruf „Platzhalter-Rückruf neu“." in rr, rr
    assert not s.js("document.querySelector('.btn.ghost')")

    # Die fünfte Karte: der Antrag der Prüferin aus Ablauf 1 (Artikel vor der ersten Prüfung).
    # Rückfrage „Bestätigen“: EIN roter Hauptknopf, der Rückruf-Hinweis, Anmerkung; danach steht die Nummer am Artikel.
    tippe(s, f'[data-act="bestaetigen"][data-id="{a_rr}"]')
    assert da(s, "document.querySelector('dialog[open] #ba-ok')", 10), "Rückfrage „Bestätigen“"
    o = oben(s)
    assert o["haupt"] == ["ba-ok"] and text(s, "dialog[open] #ba-ok") == "Bestätigen", o
    assert "trifft der Rückruf ihn nicht mehr" in o["text"] and "Platzhalter-Rückruf neu" in o["text"], o
    assert not s.tippen("#ba-antwort", "Platzhalter Anmerkung")
    tippe(s, "#ba-ok")
    assert da(s, "!document.querySelector('dialog[open]')", 10), oben(s)
    assert antrag_status(u, a_rr) == "bestaetigt"
    assert u.sql("SELECT serial_no FROM mat_item WHERE id = ?", (d["rr"],))[0]["serial_no"] == "PH-RR-NEU"
    # Rückfrage „Ablehnen“: endgültig (rot umrandet, kein roter Hauptknopf), Begründung Pflicht.
    assert da(s, f"document.querySelector('[data-act=\"antrag-ablehnen\"][data-id=\"{a_fest}\"]')", 10)
    tippe(s, f'[data-act="antrag-ablehnen"][data-id="{a_fest}"]')
    assert da(s, "document.querySelector('dialog[open] #aa-ablehnen')", 10), "Rückfrage „Ablehnen“"
    o = oben(s)
    assert o["haupt"] == [] and ["aa-ablehnen", "btn danger", "Ablehnen"] in o["knoepfe"], o
    vorher = len(u.protokoll)
    tippe(s, "#aa-ablehnen")
    assert da(s, "document.querySelector('dialog[open] #aa-antwort')", 5)
    assert not [p for m, p, _ in u.protokoll[vorher:] if m == "POST"]
    assert not s.tippen("#aa-antwort", "Platzhalter: Nummer stimmt")
    tippe(s, "#aa-ablehnen")
    assert da(s, "!document.querySelector('dialog[open]')", 10), oben(s)
    assert antrag_status(u, a_fest) == "abgelehnt"
    # Zurückziehen auf der eigenen Karte.
    assert da(s, f"document.querySelector('[data-act=\"antrag-zurueck\"][data-id=\"{a_wart}\"]')", 10)
    tippe(s, f'[data-act="antrag-zurueck"][data-id="{a_wart}"]')
    assert da(s, "document.querySelector('dialog[open] #c-ok')", 10)
    tippe(s, "dialog[open] #c-ok")
    assert da(s, f"!document.querySelector('[data-id=\"{a_wart}\"]')", 10)
    assert antrag_status(u, a_wart) == "zurueckgezogen"

    # Ersetzt: test_material_antrag.py::test_oberflaeche_17 und ::test_oberflaeche_statisch (CSS der Marken und Karten) –
    # „erledigt“: Marke je Ausgang in eigener Farbe, Karte mit farbigem Rand, Ergebnis als Satz.
    tippe(s, '.mat-filter [data-f="erledigt"]')
    n = u.sql("SELECT COUNT(*) AS n FROM mat_item_change WHERE status != 'offen' AND group_id IS NULL")[0]["n"]
    assert da(s, f"document.querySelectorAll('article.mat-antrag').length === {n}", 10), ("erledigt", n)
    marken = s.js("""Object.fromEntries([...document.querySelectorAll('article.mat-antrag')].map((k) => {
        const m = k.querySelector('.mat-mstatus'); const c = getComputedStyle(m);
        return [m.textContent.trim(), { bg: c.backgroundColor, farbe: c.color, rand: getComputedStyle(k).borderLeftColor,
                                        satz: k.querySelector('.mat-meldung-ergebnis').textContent.replace(/\\s+/g, ' ').trim() }]; }))""")
    assert set(marken) == {"bestätigt", "abgelehnt", "zurückgezogen"}, marken
    # Die Farben kommen aus den Tokens (bestätigt: --co-success-fl/--ok, zurückgezogen: --co-note-fl/--co-note-ka) –
    # gemessen an einem Probe-Element mit genau diesen Tokens, nicht als feste Werte.
    token = s.js("""(() => { const p = document.createElement('span'); document.body.appendChild(p); const r = {};
        for (const [n, eig] of [['--co-success-fl', 'backgroundColor'], ['--ok', 'color'], ['--co-note-fl', 'backgroundColor'],
                                ['--co-note-ka', 'color']]) {
          p.style.backgroundColor = ''; p.style.color = ''; p.style[eig] = `var(${n})`; r[n] = getComputedStyle(p)[eig]; }
        p.remove(); return r; })()""")
    assert marken["bestätigt"]["bg"] == token["--co-success-fl"] and marken["bestätigt"]["rand"] == token["--ok"], \
        (marken, token)
    assert marken["zurückgezogen"]["bg"] == token["--co-note-fl"] and \
        marken["zurückgezogen"]["rand"] == token["--co-note-ka"], (marken, token)
    assert marken["bestätigt"]["bg"] != marken["abgelehnt"]["bg"], marken
    assert marken["bestätigt"]["satz"].startswith("Bestätigt von") and \
        marken["bestätigt"]["satz"].endswith(": Platzhalter Anmerkung"), marken
    assert marken["abgelehnt"]["satz"].endswith(": Platzhalter: Nummer stimmt"), marken
    assert marken["zurückgezogen"]["satz"].startswith("Vom Antragsteller zurückgezogen am"), marken

    # Ersetzt: Beschriftungen des Journals in material.js (test_material_antrag.py::test_oberflaeche_statisch, ::
    # test_oberflaeche_pruefung, ::test_oberflaeche_17) – das Journal des Artikels benennt Aktionen und Felder.
    beantragen(w, d["fest"], manufactured_on="2024-02")
    for iid, erwartet in ((d["rr"], ("Änderung beantragt", "Änderung bestätigt (Antrag)", "Änderungsantrag Nr.",
                                     "beantragt von", "Begründung", "Anmerkung", "Rückruf trifft ihn nicht mehr",
                                     "Rückruf trifft ihn jetzt")),
                          (d["fest"], ("Änderungsantrag abgelehnt", "Begründung der Ablehnung",
                                       "Änderungsantrag zurückgezogen"))):
        vorbereiten(s, f"/materialablage/artikel/{iid}", '[data-act="bearbeiten"]')
        s.js("document.querySelectorAll('details').forEach((x) => { x.open = true; })")
        s.js("[...document.querySelectorAll('button')].filter((b) => /^(Alle|Mehr|Weitere)/.test(b.textContent.trim()))"
             ".forEach((b) => b.click())")
        s.b.warten(0.3)
        journal = s.js("[...document.querySelectorAll('h2')].find((h) => h.textContent.startsWith('Journal'))"
                       ".closest('section').textContent.replace(/\\s+/g, ' ')")
        for wort in erwartet:
            assert wort in journal, (wort, journal[:1500])

    # Ersetzt: test_material_antrag_zustaendig.py::test_oberflaeche_statisch – Katalog → Produktmeldungen ohne
    # Bereichswahl und ohne Anträge; die Blase dort zählt nur Produktmeldungen (die Material-Verwaltung entscheidet hier
    # den offenen Antrag am Artikel „fest“ mit).
    als(u, s, "matverwaltung")
    assert mv.get(f"{API}/antraege?nur_zahl=1").json["zu_entscheiden"] >= 1
    vorbereiten(s, "/materialablage/katalog/meldungen", "main h1")
    assert da(s, "document.querySelector('h1') && document.querySelector('h1').textContent.includes('Produktmeldungen')", 10)
    s.b.warten(0.5)
    assert s.js("!document.querySelector('.mat-bereiche') && !document.querySelector('article.mat-antrag')")
    vorbereiten(s, "/materialablage/katalog", "#kat-meldungen")
    s.b.warten(0.5)
    assert s.js("document.querySelector('#kat-meldungen').hidden") is True


# --- 4. Ordner ohne Materialwart -------------------------------------------------------------------------------------------

def ohne_materialwart(u, d, s):
    # Ersetzt: test_material_antrag_nachbesserung.py::test_oberflaeche_statisch (Prüfung Ablauf 3/4, Sicherheit 4) – die
    # Rückmeldung nach „Antrag senden“ nennt im Rückfall die Material-Verwaltung, die Karte sagt neutral, was sie tun
    # kann (nicht „ist benachrichtigt“).
    from app.material.services import antrag
    als(u, s, "pruefer")
    vorbereiten(s, f"/materialablage/artikel/{d['ohne']}", '[data-act="antrag"]')
    tippe(s, '[data-act="antrag"]')
    assert da(s, "document.querySelector('dialog[open] #aa-sn')"), "Antragsdialog"
    s.js("(() => { const f = document.getElementById('aa-sn'); f.value = 'PH-OHNE-2'; })()")
    assert not s.tippen("#aa-grund", "Platzhalter ohne Materialwart")
    with mails(antrag) as post:
        tippe(s, "#aa-ok")
        assert da(s, "!document.querySelector('dialog[open]')", 10), oben(s)
        assert toast(s) == "Antrag gesendet – die Material-Verwaltung bekommt eine Mail.", text(s, "#toast")
    assert post and all("du gehörst zur Material-Verwaltung" in m[2] for m in post), post
    vorbereiten(s, "/materialablage/bestand/antraege", ".mat-filter")
    warten_auf_karten(s)
    aid = offener_antrag(u, d["ohne"])
    karte = s.js(f"document.querySelector('[data-id=\"{aid}\"]').closest('article').textContent.replace(/\\s+/g, ' ')")
    assert "Dieser Ordner hat zurzeit keinen Materialwart mit Freigabe „verwalten“ – die Material-Verwaltung kann sich " \
           "die Freigabe dort geben und dann entscheiden." in karte, karte
    assert "ist benachrichtigt" not in s.js("document.body.textContent")
    # Die eigene Karte der Prüferin: nur „Zurückziehen“, kein Bestätigen oder Ablehnen; keine Blase für sie.
    assert s.js(f"[...document.querySelector('[data-id=\"{aid}\"]').closest('article').querySelectorAll('.btn')]"
                ".map((b) => b.dataset.act)") == ["antrag-zurueck"]
    vorbereiten(s, "/materialablage/bestand", "#bst-antraege")
    s.b.warten(0.5)
    assert s.js("document.querySelector('#bst-antraege').hidden") is True


# --- 5. Konto löschen ------------------------------------------------------------------------------------------------------

def konto_loeschen(u, d, s):
    # Ersetzt: test_material_antrag.py::test_oberflaeche_statisch (admin.js) – der Dialog „Konto löschen“ nennt die
    # Änderungsanträge, die den Namen behalten (ohne zu löschen).
    als(u, s, "admin")
    s.oeffnen("/leitstelle", warten=0.5)
    pid = u.ids["pruefer"]
    assert da(s, f"document.querySelector('#users tr[data-id=\"{pid}\"] [data-act=delete]')", 15), "Konten"
    s.js(f"document.querySelector('#users tr[data-id=\"{pid}\"] [data-act=delete]').click()")
    assert da(s, "document.querySelector('dialog[open] #u-folgen .notice')", 10), "Folgen"
    folgen = text(s, "dialog[open] #u-folgen")
    n = u.sql("SELECT COUNT(*) AS n FROM mat_item_change WHERE created_by = ? AND group_id IS NULL", (pid,))[0]["n"]
    assert n > 1 and f"{n} Änderungsanträge behalten den Namen." in folgen, (n, folgen)
    tippe(s, "dialog[open] [data-close]")
    alle_zu(s)
    assert u.sql("SELECT COUNT(*) AS n FROM users WHERE id = ?", (pid,))[0]["n"] == 1


# --- 6. Erinnerungen und Mailversand auf der Übersicht (Funktion „erinnerung“) ---------------------------------------------

def _probelauf_oeffnen(s):
    tippe(s, "#mat-erinnerungen [data-act=probelauf]")
    assert da(s, "document.querySelector('dialog[open].mat-probelauf .mat-probemail')", 10), "Probelauf"


def _probemails(s):
    """Je Mail im Probelauf der Text der Zeile (summary) und ob sie die Marke DEMO trägt."""
    return s.js("""[...document.querySelectorAll('dialog[open] .mat-probemail > summary')].map((x) => {
      const k = x.cloneNode(true); k.querySelectorAll('.mat-demo').forEach((m) => m.remove());
      return [k.textContent.replace(/\\s+/g, ' ').trim(), !!x.querySelector('.mat-demo')]; })""")


def erinnerungen(u, d, s):
    heute = datetime.now(ZoneInfo("Europe/Berlin")).date()
    gid = u.adm.post(f"{API}/ordner", json={"name": "Platzhalter Erinnerung", "kind": "gliederung"}).json["ordner"]["id"]
    lager = ordner(u.adm, gid, "Platzhalter Erinnerungslager")
    _, wart_id = konto_mit_namen(u.app, u.adm, "erinnerung-wart@example.org", name="Erinnerung Wart")
    _, inh_id = konto_mit_namen(u.app, u.adm, "erinnerung-inhaber@example.org", name="Erinnerung Inhaberin")
    freigeben(u.adm, gid, wart_id, "verwalten")
    freigeben(u.adm, gid, inh_id, "lesen", bis=heute + timedelta(days=10))
    iid = neuer_artikel(u.adm, d["ids"]["hms"], lager, serial_no="PH-ERI-1")["id"]
    zustand(u.app, iid, next_due_on=(heute + timedelta(days=5)).isoformat(), last_inspected_on="2025-01-15")
    als(u, s, "matverwaltung")

    # Ersetzt: test_material_erinnerung.py::test_inhaber und ::test_demo_probelauf (material.js, probelaufDialog) – die
    # Zeile je Mail nennt „n eigene Freigaben“ (mailZahlen; eine Mail nur dafür ohne leere Zahlen), der Dialog hat EINEN
    # Knopf („Schließen“, grau, data-close); ohne DEMO im Bestand kein Kästchen.
    vorbereiten(s, "/materialablage", "#mat-erinnerungen")
    _probelauf_oeffnen(s)
    zeilen_ = dict(_probemails(s))
    inhaberin = next(z for z in zeilen_ if z.startswith("Erinnerung Inhaberin"))
    assert inhaberin == "Erinnerung Inhaberin – 1 eigene Freigabe" and not zeilen_[inhaberin], zeilen_
    wart = next(z for z in zeilen_ if z.startswith("Erinnerung Wart"))
    assert wart.endswith("– 1 Artikel, 1 Freigabe"), wart
    knoepfe = oben(s)["knoepfe"]
    assert len(knoepfe) == 1 and knoepfe[0][1:] == ["btn secondary", "Schließen"], knoepfe
    assert s.js("document.querySelector('dialog[open] .btn').hasAttribute('data-close')")
    assert not s.js("document.querySelector('#pl-demo')"), "Kästchen ohne DEMO"
    alle_zu(s)

    # Eine Freigabe eines DEMO-Kontos läuft ab: Sie wird ausgelassen, das Kästchen „DEMO-Bestand einbeziehen (nur
    # Ansicht)“ erscheint; Umschalten lädt mit ?demo=1 neu, der Fokus bleibt am (jetzt angehakten) Kästchen, die Mail
    # des DEMO-Kontos trägt die Marke.
    freigeben(u.adm, gid, u.ids["mitglied"], "lesen", bis=heute + timedelta(days=12))
    vorbereiten(s, "/materialablage", "#mat-erinnerungen")
    _probelauf_oeffnen(s)
    assert "Ausgelassen: 1 DEMO-Freigabe" in text(s, "dialog[open]"), text(s, "dialog[open]")
    assert text(s, "dialog[open] .mat-probelauf-demo") == "DEMO-Bestand einbeziehen (nur Ansicht)"
    assert s.js("document.querySelector('#pl-demo').checked") is False
    assert not any(demo for _, demo in _probemails(s))
    vor = len(anfragen_netz(s, "/erinnerungen/probelauf"))
    tippe(s, "#pl-demo")
    # Erst die neu geladene Fassung abwarten – das alte Kästchen ist gleich nach dem Tippen schon angehakt.
    assert da(s, "[...document.querySelectorAll('dialog[open] p.notice')].some((x) => "
                 "x.textContent.includes('DEMO-Bestand einbezogen – nur zur Ansicht.'))", 10), "Umschalten"
    assert da(s, "(() => { const f = document.querySelector('#pl-demo'); "
                 "return f.checked && !f.disabled && document.activeElement === f; })()", 3), "Kästchen nach dem Neuladen"
    neu = anfragen_netz(s, "/erinnerungen/probelauf")[vor:]
    assert len(neu) == 1 and neu[0].endswith("/api/material/erinnerungen/probelauf?demo=1"), neu
    mitglied = [[z, demo] for z, demo in _probemails(s) if z.startswith("Übungskonto mitglied")]
    assert mitglied == [["Übungskonto mitglied – 1 eigene Freigabe", True]], _probemails(s)
    assert len(oben(s)["knoepfe"]) == 1
    # Umschalten, aber der Dialog ist zu, bevor die Antwort kommt: Er öffnet sich nicht wieder (Prüfung vom 19.10.2026).
    s.js("""(() => { const f = window.fetch; window.fetch = (a, o) => String(a).includes('/erinnerungen/probelauf')
      ? new Promise((r) => setTimeout(r, 600)).then(() => f(a, o)) : f(a, o); })()""")
    tippe(s, "#pl-demo")
    tippe(s, "dialog[open] [data-close]")
    assert da(s, "!document.querySelector('dialog[open]')", 5), "Dialog zu"
    s.b.warten(1.2)
    assert not s.js("document.querySelector('dialog[open]')"), "Dialog nach dem Schließen wieder geöffnet"
    assert len(anfragen_netz(s, "/erinnerungen/probelauf")) == vor + 2
    alle_zu(s)

    # Ersetzt: test_material_mailprotokoll.py::test_oberflaeche_kasten (material.js mailZeile … mailKastenLeeren,
    # material.css) – Kasten „Mailversand“ mit 22 offenen Zeilen.
    ref = konto_ref(u.app, wart_id)
    ids = [mailfehler_einfuegen(u.app, ref, gid, betreff=f"Platzhalter-Betreff {n:02d}") for n in range(22)]
    vorbereiten(s, "/materialablage", "#mat-mail-tabelle")
    kasten = s.js("""(() => { const k = document.querySelector('#mat-mail'), t = k.querySelector('#mat-mail-titel');
      return { titel: [t.tagName, t.textContent.trim(), t.getAttribute('tabindex')],
               spalten: [...k.querySelectorAll('thead th')].map((x) => x.textContent.trim()),
               zeilen: k.querySelectorAll('tbody tr').length,
               mehr: k.querySelector('#mat-mail-mehr').textContent.replace(/\\s+/g, ' ').trim(),
               text: k.textContent, ghost: k.querySelectorAll('.btn.ghost').length, danger: k.querySelectorAll('.btn.danger').length,
               alle: [k.querySelector('#mat-mail-alle').className, k.querySelector('#mat-mail-alle').textContent.trim()] }; })()""")
    assert kasten["titel"] == ["H2", "Mailversand", "-1"], kasten["titel"]
    assert kasten["spalten"] == ["Mail", "Empfänger", "Fehler", "Aktionen"], kasten["spalten"]
    assert kasten["zeilen"] == 20 and kasten["mehr"] == "… und 2 weitere. Weitere anzeigen", kasten
    assert "deiner Sicht" not in kasten["text"] and kasten["ghost"] == 0 and kasten["danger"] == 0, kasten
    assert kasten["alle"] == ["btn secondary small", "Alle erledigt"], kasten["alle"]
    # Fehler: erst der deutsche Text, darunter klein die gereinigte Antwort des Mailservers.
    fehler = s.js("""(() => { const td = document.querySelector('#mat-mail-tabelle tbody td.mat-mail-fehler');
      return [td.firstChild.textContent.trim(), td.lastElementChild.className, td.lastElementChild.textContent.trim()]; })()""")
    assert fehler == ["keine Verbindung zum Mailserver", "mat-mail-meldung", "[Mailserver] nicht erreichbar"], fehler
    # Karten bis 800 px Inhaltsbreite (Container „mat-seite“), darüber eine Tabelle (früher Karten bis 1100 px).
    for breite, soll in ((1000, ["table-header-group", "table-row"]), (790, ["none", "grid"])):
        s.js(f"document.querySelector('#mat').style.width = '{breite}px'")
        s.b.warten(0.1)
        ist = s.js("""[getComputedStyle(document.querySelector('#mat-mail-tabelle thead')).display,
                       getComputedStyle(document.querySelector('#mat-mail-tabelle tbody tr')).display]""")
        assert ist == soll, (breite, ist)
    s.js("document.querySelector('#mat').style.width = ''")
    # „Weitere anzeigen“: alle offenen über GET …/mailfehler, der Fokus auf der ersten dazugekommenen Zeile.
    von = len(u.protokoll)
    tippe(s, "#mat-mail-mehr [data-act=mail-mehr]")
    assert da(s, "document.querySelectorAll('#mat-mail-tabelle tbody tr').length === 22", 10), "Weitere"
    assert ("GET", "/api/material/mailfehler") in [(m, p) for m, p, _ in u.protokoll[von:]], u.protokoll[von:]
    assert not s.js("document.querySelector('#mat-mail-mehr')")
    fokus = "(document.activeElement.closest('tr') || {}).dataset"
    assert s.js(f"{fokus}.mail") == str(ids[1]), s.js(f"{fokus}.mail")     # neueste zuerst: Zeile 21 ist die zweitälteste
    # „Erledigt“: die Zeile geht, der Fokus auf „Erledigt“ der nächsten Zeile; an der letzten auf die vorige.
    reihen = s.js("[...document.querySelectorAll('#mat-mail-tabelle tbody tr')].map((x) => x.dataset.mail)")
    tippe(s, f"#mat-mail-tabelle tr[data-mail='{reihen[0]}'] [data-act=mail-erledigt]")
    assert da(s, f"!document.querySelector(\"tr[data-mail='{reihen[0]}']\")", 10), "Erledigt"
    assert s.js(f"{fokus}.mail") == reihen[1] and s.js("document.activeElement.dataset.act") == "mail-erledigt"
    tippe(s, f"#mat-mail-tabelle tr[data-mail='{reihen[-1]}'] [data-act=mail-erledigt]")
    assert da(s, f"!document.querySelector(\"tr[data-mail='{reihen[-1]}']\")", 10), "Erledigt (letzte)"
    assert s.js(f"{fokus}.mail") == reihen[-2]
    assert u.sql("SELECT COUNT(*) AS n FROM mat_mail_fehler WHERE erledigt_at IS NOT NULL")[0]["n"] == 2
    # „Alle erledigt“: Rückfrage mit EINEM roten Knopf; danach die Meldung im Kasten mit dem Fokus.
    tippe(s, "#mat-mail-alle")
    assert da(s, "document.querySelector('dialog[open] #mf-alle-ok')", 10), "Rückfrage"
    r = oben(s)
    assert "20 Zeilen als erledigt markieren?" in r["text"], r["text"]
    assert [k[1:] for k in r["knoepfe"]] == [["btn secondary", "Abbrechen"], ["btn danger", "Alle erledigt"]], r["knoepfe"]
    assert s.js("document.querySelectorAll('.btn.danger').length") == 1
    tippe(s, "#mf-alle-ok")
    assert da(s, "document.activeElement && document.activeElement.id === 'mat-mail-stand'", 10), "Fokus Meldung"
    assert text(s, "#mat-mail-stand") == "20 Zeilen erledigt." and \
        s.js("document.querySelector('#mat-mail-stand').getAttribute('tabindex')") == "-1"
    assert not s.js("document.querySelector('#mat-mail-tabelle')")
    assert not u.sql("SELECT id FROM mat_mail_fehler WHERE erledigt_at IS NULL")
    alle_zu(s)
    # Die letzte offene Zeile abgehakt: Meldung im Kasten, der Fokus auf die Überschrift.
    letzte = mailfehler_einfuegen(u.app, ref, gid, betreff="Platzhalter-Betreff letzte")
    vorbereiten(s, "/materialablage", "#mat-mail-tabelle")
    tippe(s, f"#mat-mail-tabelle tr[data-mail='{letzte}'] [data-act=mail-erledigt]")
    assert da(s, "document.activeElement && document.activeElement.id === 'mat-mail-titel'", 10), "Fokus Überschrift"
    assert text(s, "#mat-mail-stand") == "Alle Zeilen sind erledigt."


def test_browser():
    from einfuehrung_browser import Umgebung, uebersprungen
    if uebersprungen():
        print("Browser übersprungen – kein Chromium")
        return
    with Umgebung() as u:
        d = aufbauen(u)
        s = u.seite("materialwart", 1280, 900, False, angebot=False)
        try:
            for schritt in (vor_der_pruefung, nach_der_pruefung, liste, ohne_materialwart, konto_loeschen, erinnerungen):
                los = time.time()
                schritt(u, d, s)
                s.sammeln()
                assert not s.fehler, (schritt.__name__, s.fehler)
                print(f"{schritt.__name__}: bestanden ({time.time() - los:.1f} s)")
        finally:
            s.schliessen()
    print("Browser bestanden.")


if __name__ == "__main__":
    test_browser()
    print(json.dumps({"ok": True}))
