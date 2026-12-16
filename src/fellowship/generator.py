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


def _stay(stay):
    if stay.price_per_night is not None:
        price = f"price_per_night={stay.price_per_night}"
    else:
        price = f"price_per_night_per_person={stay.price_per_night_per_person}"
    extras = []
    if stay.link:
        extras.append(f"link={stay.link}")
    if stay.area:
        extras.append(f"area={stay.area}")
    if stay.description:
        extras.append(f"description={stay.description}")
    extra = (" " + " ".join(extras)) if extras else ""
    return (
        f'stay "{stay.name}" quality={stay.quality} '
        f"fits={stay.fits} {price}{extra}"
    )


def _ticket(kind, item):
    returns = f" returns={_date(item.returns)}" if item.returns else ""
    return (
        f'{kind} "{item.name}" way={item.way} '
        f"departs={_date(item.departs)}{returns} "
        f"price_per_person={item.price_per_person}"
    )


def _car(item):
    if item.price is not None:
        price = f"price={item.price}"
    else:
        price = f"price_per_person={item.price_per_person}"
    count = f" count={item.count}" if item.count is not None else ""
    return f'car "{item.name}" seats={item.seats} {price}{count}'


def _transport(item):
    kind = item.__class__.__name__.lower()
    if kind == "car":
        return _car(item)
    return _ticket(kind, item)


def _place(place):
    lines = [
        f"  {place.name} visa={place.requires_visa or '-'} "
        f"description={place.description or '-'}"
    ]
    if place.stays:
        lines.append("    stays:")
        lines.extend(f"      {_stay(stay)}" for stay in place.stays)
    else:
        lines.append("    stays: -")
    if place.transports:
        lines.append("    transports:")
        lines.extend(
            f"      {_transport(item)}" for item in place.transports
        )
    else:
        lines.append("    transports: -")
    return "\n".join(lines)


@generator("fellowship", "cena")
def cena_generator(metamodel, model, output_path, overwrite, debug, **custom_args):
    """Ispisuje procitano putovanje. Procena cene jos nije uradjena."""
    if model.__class__.__name__ != "Trip":
        raise TypeError("cena generator radi nad trip fajlom")
    imports = ", ".join(item.importURI for item in model.imports) or "-"
    print(f"trip: {model.name}")
    print(f"description: {model.description or '-'}")
    print(f"currency: {model.currency or '-'}")
    print(f"imports: {imports}")
    print("places:")
    if not model.places:
        print("  -")
    for place in model.places:
        print(_place(place))
    print("persons:")
    if not model.persons:
        print("  -")
    for person in model.persons:
        print(f"  {_person(person)}")
