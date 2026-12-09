"""Feinschliff aus den Fragen des Wiki-Artikels (26.10.2026):  python tests/test_material_feinschliff.py  oder
pytest tests/test_material_feinschliff.py

Bauentwurf entwurf_feinschliff_wiki_fragen.md mit den Entscheidungen E1 A (E-Mail im Feld „Anmeldung“ bleibt, Texte
ehrlich), E2 B („Deine PSA“ läuft auch in Ordnern mit „Erinnerungsmails aus“), E3 A (Verlauf des Kontos für die
Leitstelle), E6 C („Qualifikation 1012“ entfällt). Geprüft: die Texte von K9, K19, K21 und T statisch (E2 B im Plan und im
Tageslauf seit dem 09.12.2026 in tests/test_mat_erinnerung.py::test_psa_trotz_ordner_aus, „Artikel online“ in neuen
Protokollen in tests/test_mat_nachweis.py). E3 A (Verlauf des Kontos) steht seit dem 09.12.2026 in
tests/test_mat_freigaben.py::test_e3_verlauf_des_kontos, das Akkordeon in tests/test_mat_bestand_browser.py. Alle Namen, Seiten und Prüfpunkte sind
Platzhalter."""
import os

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lesen(pfad):
    with open(os.path.join(WURZEL, pfad), encoding="utf-8") as fh:
        return fh.read()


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
    test_texte_statisch()
