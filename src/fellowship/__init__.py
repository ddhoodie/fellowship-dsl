from datetime import date
from os.path import dirname, join

from textx import TextXSemanticError, language, metamodel_from_file


def _as_list(values):
    if not values:
        return []
    if isinstance(values, str):
        return [values]
    return list(values)


def _one(values, field):
    items = _as_list(values)
    if not items:
        return None
    if len(items) > 1:
        raise TextXSemanticError(f"{field} se piše jednom")
    return items[0]


def _normalize_trip(trip):
    # Polja unutar ponovljene grupe textX drži kao liste, iako smeju jednom.
    trip.description = _one(trip.description, "description")
    trip.currency = _one(trip.currency, "currency")


def _normalize_person(person):
    person.partner = _one(person.partner, "partner")
    person.knows = _as_list(person.knows)
    person.visas = _as_list(person.visas)
    person.free = _as_list(person.free)


def _normalize_date(value):
    raw = f"{value.day}-{value.month}-{value.year}"
    try:
        parsed = date(int(value.year), int(value.month), int(value.day))
    except ValueError as error:
        raise TextXSemanticError(f"datum {raw} ne postoji") from error
    value.day = f"{parsed.day:02d}"
    value.month = f"{parsed.month:02d}"
    value.year = f"{parsed.year:04d}"


def _normalize_period(value):
    if value.end is None:
        value.end = value.start
    start = date(int(value.start.year), int(value.start.month), int(value.start.day))
    end = date(int(value.end.year), int(value.end.month), int(value.end.day))
    if end < start:
        raise TextXSemanticError("kraj raspona je pre početka")


@language("fellowship", "*.fellas")
def fellowship_language():
    """Domen-specifični jezik za planiranje grupnih putovanja."""
    metamodel = metamodel_from_file(
        join(dirname(__file__), "fellowship.tx"),
        autokwd=True,
    )
    metamodel.register_obj_processors(
        {
            "Trip": _normalize_trip,
            "Person": _normalize_person,
            "Date": _normalize_date,
            "FreePeriod": _normalize_period,
        }
    )
    return metamodel
