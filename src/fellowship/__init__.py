from datetime import date, timedelta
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
    metamodel.register_obj_processors(
        {
            "Trip": _normalize_trip,
            "Person": _normalize_person,
            "Date": _normalize_date,
            "DateRange": _normalize_date_range,
            "PeriodSpec": _normalize_period_spec,
            "FreeWindow": _normalize_free_window,
        }
    )
    return metamodel
