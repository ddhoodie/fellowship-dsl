from textx import generator


def _date(value):
    return f"{value.day}-{value.month}-{value.year}"


def _list(values):
    return ", ".join(values) if values else "-"


def _period(item):
    start = _date(item.start)
    end = _date(item.end)
    if start == end:
        return start
    return f"{start} .. {end}"


def _person(person):
    free = ", ".join(_period(item) for item in person.free) or "-"
    return (
        f"{person.name} knows={_list(person.knows)} "
        f"partner={person.partner or '-'} "
        f"visas={_list(person.visas)} free={free}"
    )


@generator("fellowship", "cena")
def cena_generator(metamodel, model, output_path, overwrite, debug, **custom_args):
    """Ispisuje procitano putovanje. Procena cene jos nije uradjena."""
    places = ", ".join(place.name for place in model.places) or "-"
    print(f"trip: {model.name}")
    print(f"description: {model.description or '-'}")
    print(f"currency: {model.currency or '-'}")
    print(f"places: {places}")
    print("persons:")
    if not model.persons:
        print("  -")
    for person in model.persons:
        print(f"  {_person(person)}")
