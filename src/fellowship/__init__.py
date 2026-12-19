from datetime import date, timedelta
from os.path import dirname, join

from textx import TextXSemanticError, language, metamodel_from_file
from textx.scoping.providers import PlainNameImportURI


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


def _required(values, field):
    value = _one(values, field)
    if value is None:
        raise TextXSemanticError(f"{field} je obavezno")
    return value


def _exactly_one_of(first_values, first_name, second_values, second_name):
    first = _one(first_values, first_name)
    second = _one(second_values, second_name)
    if first is None and second is None:
        raise TextXSemanticError(
            f"piše se tačno jedno od: {first_name}, {second_name}"
        )
    if first is not None and second is not None:
        raise TextXSemanticError(
            f"piše se tačno jedno od: {first_name}, {second_name}"
        )
    return first, second


def _non_negative(value, field):
    if value is not None and value < 0:
        raise TextXSemanticError(f"{field} ne sme biti negativno")
    return value


def _positive_int(value, field):
    if value is None:
        return None
    if value < 1:
        raise TextXSemanticError(f"{field} mora biti najmanje 1")
    return value


def _to_date(value):
    return date(int(value.year), int(value.month), int(value.day))


def _daterange_dates(item):
    start = _to_date(item.start)
    end = _to_date(item.end)
    days = []
    current = start
    while current <= end:
        days.append(current)
        current += timedelta(days=1)
    return days


def _is_week_part(item):
    return hasattr(item, "kind") and item.kind in ("weekends", "workdays")


def _matches_week_part(day, kind):
    if kind == "weekends":
        return day.weekday() >= 5
    return day.weekday() < 5


def _expand_period_spec(spec, context=None):
    items = _as_list(spec.items)
    explicit = set()
    kinds = []
    for item in items:
        if _is_week_part(item):
            kinds.append(item.kind)
        else:
            explicit.update(_daterange_dates(item))

    result = set(explicit)
    if not kinds:
        return result

    base = set(context) if context is not None else set(explicit)
    if not base:
        raise TextXSemanticError(
            "weekends/workdays trebaju okvir od datuma"
        )
    for kind in kinds:
        result.update(day for day in base if _matches_week_part(day, kind))
    return result


def _format_day(day):
    return f"{day.day:02d}-{day.month:02d}-{day.year:04d}"


def _ensure_subset(child, parent, child_name, parent_name):
    extra = child - parent
    if not extra:
        return
    sample = _format_day(min(extra))
    raise TextXSemanticError(
        f"{child_name} ne staje u {parent_name} (npr. {sample})"
    )


def _normalize_trip(trip):
    # Polja unutar ponovljene grupe textX drži kao liste, iako smeju jednom.
    trip.description = _one(trip.description, "description")
    trip.currency = _one(trip.currency, "currency")
    trip.imports = _as_list(getattr(trip, "imports", None))
    trip.places = _as_list(getattr(trip, "places", None))
    trip.persons = _as_list(getattr(trip, "persons", None))


def _merge_imported(model, _metamodel):
    if model.__class__.__name__ != "Trip":
        return

    seen_places = {place.name for place in model.places}
    seen_persons = {person.name for person in model.persons}

    for imp in model.imports:
        loaded = getattr(imp, "_tx_loaded_models", None) or []
        if not loaded:
            raise TextXSemanticError(f"import nije učitan: {imp.importURI}")
        for lib in loaded:
            if lib.__class__.__name__ != "Library":
                raise TextXSemanticError(
                    f"import mora da sadrži samo place i person: {imp.importURI}"
                )
            for place in _as_list(lib.places):
                if place.name in seen_places:
                    raise TextXSemanticError(f"place {place.name} se ponavlja")
                seen_places.add(place.name)
                model.places.append(place)
            for person in _as_list(lib.persons):
                if person.name in seen_persons:
                    raise TextXSemanticError(f"person {person.name} se ponavlja")
                seen_persons.add(person.name)
                model.persons.append(person)

    _validate_partners(model)


def _validate_partners(trip):
    persons = {person.name: person for person in trip.persons}
    for person in trip.persons:
        for wish in person.wants:
            if wish.with_partner and not person.partner:
                raise TextXSemanticError(
                    f"person {person.name}: with partner zahteva partner"
                )

        partner = persons.get(person.partner)
        if partner is not None and partner.partner not in (None, person.name):
            raise TextXSemanticError(
                f"person {person.name}: partner {partner.name} "
                f"ima drugog partnera ({partner.partner})"
            )


def _normalize_place(place):
    place.description = _one(place.description, "description")
    place.requires_visa = _one(place.requires_visa, "requires_visa")
    stays_blocks = _as_list(place.stays)
    transports_blocks = _as_list(place.transports)
    if len(stays_blocks) > 1:
        raise TextXSemanticError("stays se piše jednom")
    if len(transports_blocks) > 1:
        raise TextXSemanticError("transports se piše jednom")
    place.stays = list(stays_blocks[0].stays) if stays_blocks else []
    place.transports = (
        list(transports_blocks[0].transports) if transports_blocks else []
    )


def _normalize_stay(stay):
    stay.quality = _required(stay.quality, "quality")
    stay.fits = _positive_int(_required(stay.fits, "fits"), "fits")
    price_night, price_person = _exactly_one_of(
        stay.price_per_night,
        "price_per_night",
        stay.price_per_night_per_person,
        "price_per_night_per_person",
    )
    stay.price_per_night = _non_negative(price_night, "price_per_night")
    stay.price_per_night_per_person = _non_negative(
        price_person, "price_per_night_per_person"
    )
    stay.link = _one(stay.link, "link")
    stay.area = _one(stay.area, "area")
    stay.description = _one(stay.description, "description")


def _normalize_ticket(ticket, kind):
    ticket.way = _required(ticket.way, "way")
    ticket.departs = _required(ticket.departs, "departs")
    ticket.returns = _one(ticket.returns, "returns")
    ticket.price_per_person = _non_negative(
        _required(ticket.price_per_person, "price_per_person"),
        "price_per_person",
    )
    if ticket.way == "return" and ticket.returns is None:
        raise TextXSemanticError(f"{kind} return zahteva returns")
    if ticket.way == "oneway" and ticket.returns is not None:
        raise TextXSemanticError(f"{kind} oneway nema returns")


def _normalize_flight(flight):
    _normalize_ticket(flight, "flight")


def _normalize_bus(bus):
    _normalize_ticket(bus, "bus")


def _normalize_car(car):
    car.seats = _positive_int(_required(car.seats, "seats"), "seats")
    price, price_person = _exactly_one_of(
        car.price,
        "price",
        car.price_per_person,
        "price_per_person",
    )
    car.price = _non_negative(price, "price")
    car.price_per_person = _non_negative(price_person, "price_per_person")
    car.count = _positive_int(_one(car.count, "count"), "count")


def _normalize_person(person):
    person.partner = _one(person.partner, "partner")
    person.knows = _as_list(person.knows)
    person.visas = _as_list(person.visas)
    person.free = _as_list(person.free)
    person.wants = _as_list(person.wants)
    refuses_blocks = _as_list(person.refuses)
    if len(refuses_blocks) > 1:
        raise TextXSemanticError("refuses se piše jednom")
    person.refuses = list(refuses_blocks[0].entries) if refuses_blocks else []


def _normalize_refuse_entry(entry):
    seasons = _one(entry.seasons, "seasons")
    entry.seasons = _as_list(seasons.items) if seasons is not None else []
    transport = _one(entry.transport, "transport")
    entry.transport = _as_list(transport.items) if transport is not None else []
    entry.dates = _one(entry.dates, "dates")
    if_going = _one(entry.if_going, "if_going")
    entry.if_going = _as_list(if_going.items) if if_going is not None else []


def _normalize_wants(wants):
    transport = _one(wants.transport, "transport")
    wants.transport = _as_list(transport.items) if transport is not None else []
    wants.with_partner = _one(wants.with_partner, "with partner") is not None
    wants.only_if = _one(wants.only_if, "only_if")
    without = _one(wants.without, "without")
    wants.without = _as_list(without.items) if without is not None else []
    wants.days = _one(wants.days, "days")
    wants.dates = _one(wants.dates, "dates")
    seasons = _one(wants.seasons, "seasons")
    wants.seasons = _as_list(seasons.items) if seasons is not None else []
    quality = _one(wants.quality, "quality")
    wants.quality = _as_list(quality.items) if quality is not None else []
    wants.people = _one(wants.people, "people")
    wants.budget = _non_negative(_one(wants.budget, "budget"), "budget")


def _normalize_int_range(value):
    if not value.has_max:
        value.max = value.min
    _positive_int(value.min, "raspon")
    if value.max < value.min:
        raise TextXSemanticError("kraj raspona je pre početka")


def _normalize_only_if_expr(expr):
    expr.terms = _as_list(expr.terms)


def _normalize_only_if_and(node):
    node.factors = _as_list(node.factors)


def _normalize_only_if_atom(atom):
    if atom.person in ("and", "or"):
        raise TextXSemanticError(f"neispravan uslov u only_if: {atom.person}")


def _normalize_dates_window(window):
    window.excepts = _as_list(window.excepts)
    if not window.excepts:
        return
    dates_days = _expand_period_spec(window.periods)
    for except_block in window.excepts:
        except_block.keeps = _as_list(except_block.keeps)
        except_days = _expand_period_spec(except_block.periods, dates_days)
        _ensure_subset(except_days, dates_days, "except", "dates")
        for keep_block in except_block.keeps:
            keep_days = _expand_period_spec(keep_block.periods, except_days)
            _ensure_subset(keep_days, except_days, "keep", "except")


def _normalize_date(value):
    raw = f"{value.day}-{value.month}-{value.year}"
    try:
        parsed = date(int(value.year), int(value.month), int(value.day))
    except ValueError as error:
        raise TextXSemanticError(f"datum {raw} ne postoji") from error
    value.day = f"{parsed.day:02d}"
    value.month = f"{parsed.month:02d}"
    value.year = f"{parsed.year:04d}"


def _normalize_date_range(value):
    if value.end is None:
        value.end = value.start
    start = _to_date(value.start)
    end = _to_date(value.end)
    if end < start:
        raise TextXSemanticError("kraj raspona je pre početka")


def _normalize_period_spec(value):
    value.items = _as_list(value.items)


def _normalize_free_window(window):
    window.excepts = _as_list(window.excepts)
    free_days = _expand_period_spec(window.periods)
    for except_block in window.excepts:
        except_block.keeps = _as_list(except_block.keeps)
        except_days = _expand_period_spec(except_block.periods, free_days)
        _ensure_subset(except_days, free_days, "except", "free")
        for keep_block in except_block.keeps:
            keep_days = _expand_period_spec(keep_block.periods, except_days)
            _ensure_subset(keep_days, except_days, "keep", "except")


@language("fellowship", "*.fellas")
def fellowship_language():
    """Domen-specifični jezik za planiranje grupnih putovanja."""
    metamodel = metamodel_from_file(
        join(dirname(__file__), "fellowship.tx"),
        autokwd=True,
    )
    metamodel.register_scope_providers({"*.*": PlainNameImportURI()})
    metamodel.register_obj_processors(
        {
            "Trip": _normalize_trip,
            "Place": _normalize_place,
            "Stay": _normalize_stay,
            "Flight": _normalize_flight,
            "Bus": _normalize_bus,
            "Car": _normalize_car,
            "Person": _normalize_person,
            "Wants": _normalize_wants,
            "RefuseEntry": _normalize_refuse_entry,
            "IntRange": _normalize_int_range,
            "OnlyIfExpr": _normalize_only_if_expr,
            "OnlyIfAnd": _normalize_only_if_and,
            "OnlyIfAtom": _normalize_only_if_atom,
            "DatesWindow": _normalize_dates_window,
            "Date": _normalize_date,
            "DateRange": _normalize_date_range,
            "PeriodSpec": _normalize_period_spec,
            "FreeWindow": _normalize_free_window,
        }
    )
    metamodel.register_model_processor(_merge_imported)
    return metamodel
