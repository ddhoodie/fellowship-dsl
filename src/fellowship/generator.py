from textx import generator


def _date(value):
    return f"{value.day}-{value.month}-{value.year}"


def _list(values):
    return ", ".join(values) if values else "-"


def _is_week_part(item):
    return hasattr(item, "kind") and item.kind in ("weekends", "workdays")


def _period_item(item):
    if _is_week_part(item):
        return item.kind
    start = _date(item.start)
    end = _date(item.end)
    if start == end:
        return start
    return f"{start} .. {end}"


def _period_spec(spec):
    items = list(spec.items or [])
    if not items:
        return "-"
    if len(items) == 1:
        return _period_item(items[0])
    return "[ " + ", ".join(_period_item(item) for item in items) + " ]"


def _keep(block):
    return f"keep {_period_spec(block.periods)}"


def _except(block):
    text = f"except {_period_spec(block.periods)}"
    keeps = list(block.keeps or [])
    if not keeps:
        return text
    inner = "; ".join(_keep(item) for item in keeps)
    return f"{text} {{ {inner} }}"


def _free(window):
    text = f"free {_period_spec(window.periods)}"
    excepts = list(window.excepts or [])
    if not excepts:
        return text
    inner = "; ".join(_except(item) for item in excepts)
    return f"{text} {{ {inner} }}"


def _person(person):
    free = "; ".join(_free(window) for window in person.free) or "-"
    return (
        f"{person.name} knows={_list(person.knows)} "
        f"partner={person.partner or '-'} "
        f"visas={_list(person.visas)} {free}"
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
