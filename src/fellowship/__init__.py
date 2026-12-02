from os.path import dirname, join

from textx import TextXSemanticError, language, metamodel_from_file


def _one(values, field):
    if not values:
        return None
    if len(values) > 1:
        raise TextXSemanticError(f"{field} se piše jednom")
    return values[0]


def _normalize_trip(trip):
    # Polja unutar ponovljene grupe textX drži kao liste, iako smeju jednom.
    trip.description = _one(trip.description, "description")
    trip.currency = _one(trip.currency, "currency")


@language("fellowship", "*.fellas")
def fellowship_language():
    """Domen-specifični jezik za planiranje grupnih putovanja."""
    metamodel = metamodel_from_file(
        join(dirname(__file__), "fellowship.tx"),
        autokwd=True,
    )
    metamodel.register_obj_processors({"Trip": _normalize_trip})
    return metamodel
