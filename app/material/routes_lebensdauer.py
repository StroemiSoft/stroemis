"""Routen der Lebensdauer nach Nutzung (Schema 41, services/lebensdauer.py).

Die Seite „Lebensdauer nach Nutzung“ (/materialablage/lebensdauer) sieht die Material-Verwaltung (die
Plattform-Verwaltung eingeschlossen) – Wertetabelle und Gesamtvorschau nur lesend; ändern und „Lebensdauer neu
berechnen“ darf allein die Plattform-Verwaltung (Entscheidung F2 a, auth.is_admin). Die Vorschau der Startklasse im
Ordnerdialog sieht, wer den Ordner verwaltet; sie zählt nur Artikel mit Heimat im Zweig (Gliederungstrennung über
requires_folder). Die Nutzung selbst setzt PUT /api/material/pruefungen/<pid> („nutzung“) am eigenen Entwurf."""
from flask import jsonify, request

from ..auth import current_user, json_body
from .routes import _seite, api, seiten
from .services import Abgelehnt, lebensdauer
from .services.rechte import material_verwaltung_required, requires_folder

NUR_VERWALTUNG = ("Die Seite „Lebensdauer nach Nutzung“ sieht nur die Material-Verwaltung. Wie die Lebensdauer eines "
                  "Artikels gerechnet wird, steht an seiner Ansicht („Verlauf der Berechnung anzeigen“).")


def _nur_plattform():
    if not lebensdauer.darf_aendern(current_user()):
        raise Abgelehnt(lebensdauer.NUR_PLATTFORM, 403)


@seiten.get("/materialablage/lebensdauer")
def lebensdauer_seite():
    return _seite("lebensdauer", nur_verwaltung=NUR_VERWALTUNG)


@api.get("/lebensdauer")
@material_verwaltung_required
def lebensdauer_lesen():
    """Wertetabelle, Recht „ändern“ und Gesamtvorschau je Gliederung."""
    return jsonify(lebensdauer.seite_json(current_user()))


@api.post("/lebensdauer/vorschau")
@material_verwaltung_required
def lebensdauer_vorschau():
    """Die Gesamtvorschau mit einer gedachten Wertetabelle ({klassen: [{code, jahre, aktiv}]}) – schreibt nichts."""
    return jsonify(vorschau=lebensdauer.vorschau(json_body()))


@api.put("/lebensdauer/klassen")
@material_verwaltung_required
def lebensdauer_klassen():
    """Wertetabelle speichern und gleich neu rechnen – nur die Plattform-Verwaltung."""
    _nur_plattform()
    erg = lebensdauer.tabelle_aendern(json_body())
    return jsonify(dict(lebensdauer.seite_json(current_user()), ergebnis=erg))


@api.post("/lebensdauer/berechnen")
@material_verwaltung_required
def lebensdauer_berechnen():
    """„Lebensdauer neu berechnen“ – nur die Plattform-Verwaltung."""
    _nur_plattform()
    erg = lebensdauer.neu_berechnen()
    return jsonify(dict(lebensdauer.seite_json(current_user()), ergebnis=erg))


@api.get("/ordner/<int:fid>/startklasse-vorschau")
@requires_folder("verwalten", "fid")
def startklasse_vorschau(fid):
    """Vorschau im Ordnerdialog: ?klasse=<Code> oder leer („wie darüber“) – jetzt gegen „mit dieser Startklasse“."""
    return jsonify(lebensdauer.startklasse_vorschau(fid, request.args.get("klasse") or None))
