"""Feinschliff aus den Fragen des Wiki-Artikels (26.10.2026):  python tests/test_material_feinschliff.py  oder
pytest tests/test_material_feinschliff.py

Bauentwurf entwurf_feinschliff_wiki_fragen.md mit den Entscheidungen E1 A (E-Mail im Feld „Anmeldung“ bleibt, Texte
ehrlich), E2 B („Deine PSA“ läuft auch in Ordnern mit „Erinnerungsmails aus“), E3 A (Verlauf des Kontos für die
Leitstelle), E6 C („Qualifikation 1012“ entfällt). Geprüft: E2 B im Plan und im Tageslauf, neue Protokolle mit
„Artikel online“, die Texte von K9, K19, K21 und T statisch. E3 A (Verlauf des Kontos) steht seit dem 09.12.2026 in
tests/test_mat_freigaben.py::test_e3_verlauf_des_kontos, das Akkordeon in tests/test_mat_bestand_browser.py. Alle Namen, Seiten und Prüfpunkte sind
Platzhalter."""
import os
import sys
import tempfile
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_material import (_flach, festschreiben, gliederung, katalog_grund, neuer_artikel, pdf_seiten,  # noqa: E402
                           protokoll_zeile, pruef_formulare, starten, umgebung)
from test_material_erinnerung import (T0, an, artikel, aufbau, lauf, planen, post, psa_log, psa_mail,  # noqa: E402
                                      psa_person, sql, uhr, um, versand, zuordnen_sql)

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lesen(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as fh:
        return fh.read()


def test_e2_psa_trotz_ordner_aus():
    """E2 B: In einem Ordner mit „Erinnerungsmails aus“ bekommen die Verwalter keine Sammelmail, die zugeordnete Person
    aber „Deine PSA“ – auch wenn sie den Ordner selbst verwaltet; abbestellt (Profil) bekommt sie nichts. Der Ordner zählt
    weiter als ausgelassen; ein nicht zugeordneter Artikel dort bleibt ganz still."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k, ids, gid, system, lager = aufbau(tmp)
        with uhr(um(T0)):
            _, pid = psa_person(app, k["adm"])
            a = artikel(app, k["wart"], ids["hms"], lager, "AUS-1", faellig=T0 + timedelta(days=10))
            b = artikel(app, k["wart"], ids["hms"], lager, "AUS-2", faellig=T0 + timedelta(days=10))
            c = artikel(app, k["wart"], ids["hms"], lager, "AUS-3", faellig=T0 + timedelta(days=10))
            zuordnen_sql(app, a["id"], pid)
            zuordnen_sql(app, b["id"], k["wart_id"])                 # der Materialwart trägt selbst ein Teil
            assert k["wart"].put(f"/api/material/ordner/{lager}", json={"reminders_off": True}).status_code == 200
            p = planen(app)
            person = psa_mail(p)
            assert person and [(e.kennung, e.psa) for e in person.eintraege] == [(a["id"], True)], person
            assert "DEINE PSA" in person.text and "AUS-1" in person.text
            wart = psa_mail(p, "wart@example.org")
            assert wart and [(e.kennung, e.psa) for e in wart.eintraege] == [(b["id"], True)], wart
            assert "\nARTIKEL\n" not in wart.text and "AUS-2" in wart.text and "AUS-3" not in wart.text
            assert all("AUS-3" not in m.text for m in p.mails)
            assert all(e.kennung != c["id"] for e in p.ohne_empfaenger)
            assert [(o["id"], o["artikel"]) for o in p.ausgelassen["ordner_aus"]] == [(lager, 3)], p.ausgelassen
            # Der Tageslauf verschickt und vermerkt sie wie jede „Deine PSA“ – einmal je Stufe.
            with versand(app), post() as liste:
                lauf(app)
            assert len(an(liste, "person@example.org")) == 1 and psa_log(app, pid) == [(a["id"], "30_tage")]
            assert len(an(liste, "wart@example.org")) == 1 and "\nARTIKEL\n" not in an(liste, "wart@example.org")[0][2]
            with versand(app), post() as liste:
                lauf(app)
            assert an(liste, "person@example.org") == []
            # Abbestellt: nichts, auch nicht als Verwalter (der Ordner ist ja aus).
            sql(app, "UPDATE users SET mat_psa_mails = 0 WHERE id = ?", (k["wart_id"],))
            sql(app, "DELETE FROM mat_reminder_log")
            p = planen(app)
            assert psa_mail(p, "wart@example.org") is None and psa_mail(p) is not None
            # Schalter wieder an: wie vorher – Verwalter unter ARTIKEL, Person unter „Deine PSA“.
            assert k["wart"].put(f"/api/material/ordner/{lager}", json={"reminders_off": False}).status_code == 200
            p = planen(app)
            assert "AUS-3" in psa_mail(p, "wart@example.org").text and psa_mail(p).eintraege[0].psa
            assert p.ausgelassen["ordner_aus"] == []
    print("E2 B bestanden.")


def test_protokoll_artikel_online():
    """T12: Der QR-Code neuer Prüfprotokolle heißt „Artikel online“ (er führt zur Artikelseite bzw. „Meine PSA“)."""
    with tempfile.TemporaryDirectory() as tmp:
        app, k = umgebung(tmp)
        ids = katalog_grund(k["adm"])
        pruef_formulare(k["katalog"], ids)
        gid, _ = gliederung(k["wart"])
        a = neuer_artikel(k["wart"], ids["hms"], gid)
        pid = starten(k["pruefer"], a["id"]).json["pruefung"]["id"]
        assert festschreiben(k["pruefer"], pid, ergebnis="einsatzbereit").status_code == 200
        zeile = protokoll_zeile(app, pid)
        text = _flach(" ".join(pdf_seiten(os.path.join(tmp, zeile["pdf_path"]))))
        assert "Artikel online" in text and "Lebenslauf online" not in text, text[:600]
        # Für veraPDF (Browserprobe/Abschluss): eine Kopie, wenn ST_PDF_KOPIE gesetzt ist.
        ziel = os.environ.get("ST_PDF_KOPIE")
        if ziel:
            with open(os.path.join(tmp, zeile["pdf_path"]), "rb") as q, open(ziel, "wb") as z:
                z.write(q.read())
    print("Protokoll „Artikel online“ bestanden.")


def test_texte_statisch():
    """Alte Wortlaute fehlen, neue stehen da (K9, K19, K21, T12, T20, T24, E1 A, E2 B, E6 C)."""
    mjs, fjs, ajs = lesen("app/material/static/material.js"), lesen("app/material/static/freigaben.js"), \
        lesen("app/static/js/admin.js")
    profil, basis, bericht = lesen("app/templates/profil.html"), lesen("app/material/templates/material/pdf/basis.html"), \
        lesen("app/material/templates/material/pdf/bericht.html")
    weg = {
        "freigaben.js": (fjs, ["Offene Prüfungen freigeben"]),
        "admin.js": (ajs, ["Offene Prüfungen freigeben", "Qualifikation 1012"]),
        "material.js": (mjs, ["ausgesonderte bei ihrer Gliederung", "Sperren und Freigaben im Jahr",
                              "Das geht nur, solange er leer ist.", "ohne Unterordner, Artikel und Prüfdurchgänge;",
                              "generisches Prüfformular von ${DARF.katalog"]),
        "basis.html": (basis, ["Lebenslauf online"]),
        "bericht.html": (bericht, ["Sperren und Freigaben im Jahr"]),
        "profil.html": (profil, ["Qualifikation 1012"]),
    }
    for name, (text, alt) in weg.items():
        for w in alt:
            assert w not in text, (name, w)
    da = {
        "freigaben.js": (fjs, ["→ „Offene Prüfungen“ mit „Reservierung aufheben“."]),
        "admin.js": (ajs, ["→ „Offene Prüfungen“ mit „Reservierung aufheben“.", "> Prüfer (Sachkundiger)${S.info(\"Prüfer\", "]),
        "material.js": (mjs, [
            # Menüeinträge seit UI/UX vor dem Merge (A3 e) kurz – die Bedingungen nennt die Rückfrage darunter.
            'satz: "Alle Artikel hier und darunter – für Excel."',
            "Sperren und Freiprüfungen im Jahr",
            '{ text: "Löschen", satz: "Nur ein leerer Ordner.", attrs: \'data-act="loeschen"\' }',
            "endgültig löschen? Danach ist er weg. Das geht nur bei einem leeren Ordner – ohne Unterordner und Artikel, "
            "ohne Prüfdurchgänge und Set-Protokolle,",
            "„Deine PSA“ an die Personen, denen hier etwas zugeordnet ist",
            # K9: geerbtes generisches Formular in der Angabenzeile der Kategorie – seit dem Formular-Pool (Schritt 38)
            # das Standard-Prüfformular der nächsten Oberkategorie mit einem („geerbt von“).
            "pfad.slice(0, -1).reverse().find((x) => x.standard_formular)",
            'Standard-Prüfformular <a href="/materialablage/katalog/formular/${std.version_id}">',
            'data-act="kategorie" data-id="${geerbt.id}">„${esc(geerbt.name)}“</a>']),
        "basis.html": (basis, ['<div class="qr-titel">Artikel online</div>']),
        "bericht.html": (bericht, ["Sperren und Freiprüfungen im Jahr"]),
        "profil.html": (profil, ["Urkundennummer (Prüfernummer)</label>", "zusammen mit deiner Anmeldung (E-Mail-Adresse)",
                                 "auch wenn der Materialwart für den Ordner die Erinnerungsmails abgeschaltet hat"]),
    }
    for name, (text, neu) in da.items():
        for w in neu:
            assert w in text, (name, w)
    print("Texte bestanden.")


if __name__ == "__main__":
    test_e2_psa_trotz_ordner_aus()
    test_protokoll_artikel_online()
    test_texte_statisch()
