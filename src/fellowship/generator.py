from textx import generator

from fellowship.diagnostics import diagnose_place
from fellowship.matching import find_proposals
from fellowship.pricing import estimate_proposal, money
from fellowship.warnings import FAR_TICKET_DAYS, trip_warnings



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


def _dates(window):
    text = _period_spec(window.periods)
    excepts = list(window.excepts or [])
    if not excepts:
        return text
    inner = "; ".join(_except(item) for item in excepts)
    return f"{text} {{ {inner} }}"


def _int_range(value):
    if value.min == value.max:
        return str(value.min)
    return f"{value.min}..{value.max}"


def _only_if_atom(atom, parent_is_and=False):
    if atom.expr is not None:
        text = _only_if(atom.expr)
        if parent_is_and and len(atom.expr.terms) > 1:
            return f"({text})"
        return text
    return atom.person


def _only_if_and(node):
    factors = list(node.factors or [])
    is_and = len(factors) > 1
    return " and ".join(
        _only_if_atom(factor, parent_is_and=is_and) for factor in factors
    )


def _only_if(expr):
    return " or ".join(_only_if_and(term) for term in (expr.terms or []))


def _wants(wants):
    parts = [f"wants {wants.place}"]
    if wants.transport:
        parts.append(f"transport={_list(wants.transport)}")
    if wants.with_partner:
        parts.append("with_partner=yes")
    if wants.only_if is not None:
        parts.append(f"only_if=({_only_if(wants.only_if)})")
    if wants.without:
        parts.append(f"without={_list(wants.without)}")
    if wants.days is not None:
        parts.append(f"days={_int_range(wants.days)}")
    if wants.dates is not None:
        parts.append(f"dates={_dates(wants.dates)}")
    if wants.seasons:
        parts.append(f"seasons={_list(wants.seasons)}")
    if wants.quality:
        parts.append(f"quality={_list(wants.quality)}")
    if wants.people is not None:
        parts.append(f"people={_int_range(wants.people)}")
    if wants.budget is not None:
        parts.append(f"budget={wants.budget}")
    return " ".join(parts)


def _refuse(entry):
    parts = [entry.place]
    if entry.seasons:
        parts.append(f"seasons={_list(entry.seasons)}")
    if entry.transport:
        parts.append(f"transport={_list(entry.transport)}")
    if entry.dates is not None:
        parts.append(f"dates={_dates(entry.dates)}")
    if entry.if_going:
        parts.append(f"if_going={_list(entry.if_going)}")
    if len(parts) == 1:
        return f"{entry.place} {{}}"
    return " ".join(parts)


def _person(person):
    free = "; ".join(_free(window) for window in person.free) or "-"
    lines = [
        f"  {person.name} knows={_list(person.knows)} "
        f"partner={person.partner or '-'} "
        f"visas={_list(person.visas)} {free}"
    ]
    if person.wants:
        lines.append("    wants:")
        lines.extend(f"      {_wants(item)}" for item in person.wants)
    if person.refuses:
        lines.append("    refuses:")
        lines.extend(f"      {_refuse(item)}" for item in person.refuses)
    return "\n".join(lines)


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
    """Ispisuje putovanje, moguće grupe i procene cene."""
    if model.__class__.__name__ != "Trip":
        raise TypeError("cena generator radi nad trip fajlom")
    print("warnings:")
    warnings = trip_warnings(model)
    if warnings:
        for warning in warnings:
            print(f"  {warning}")
    else:
        print("  -")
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
        print(_person(person))
    print("proposals:")
    found = False
    places = {place.name: place for place in model.places}
    usable_by_place = {place.name: [] for place in model.places}
    for proposal in find_proposals(model):
        place = places[proposal.place]
        estimate = estimate_proposal(model, proposal)
        if estimate is None and place.stays and place.transports:
            continue
        found = True
        usable_by_place[proposal.place].append((proposal, estimate))
        overruns = {
            item.person: item for item in estimate.overruns
        } if estimate is not None else {}
        members = ", ".join(
            f"{name} (over budget by {money(overruns[name].amount)} "
            f"{model.currency or '-'})" if name in overruns else name
            for name in proposal.people
        )
        details = "estimate=unavailable"
        if estimate is not None:
            details = (
                f'stay_sample="{estimate.stay}" '
                f"fits_delta={estimate.stay_fits_difference} "
                f'transport_sample="{estimate.transport}" '
                f"per_person={money(estimate.per_person)} {model.currency or '-'}"
            )
            if len(estimate.stay_candidates) > 1:
                details += f" stay_candidates={_list(estimate.stay_candidates)}"
            if len(estimate.transport_candidates) > 1:
                details += f" transport_candidates={_list(estimate.transport_candidates)}"
            if estimate.vehicles is not None:
                details += f" vehicles={estimate.vehicles}"
            if (
                estimate.ticket_days_difference is not None
                and estimate.ticket_days_difference >= FAR_TICKET_DAYS
            ):
                details += f" ticket_date_diff={estimate.ticket_days_difference}d"
        print(
            f"  {proposal.place}: {members} "
            f"{_date(proposal.departure)} .. {_date(proposal.return_date)} "
            f"nights={proposal.nights} transport={proposal.transport} "
            f"quality={proposal.quality} {details}"
        )
    if not found:
        print("  -")

    explanations = [
        diag
        for place in model.places
        if (diag := diagnose_place(model, place, usable_by_place[place.name])) is not None
    ]
    if explanations:
        print("explanations:")
        for diag in explanations:
            if diag.status == "over_budget":
                print(f"  {diag.place}: proposals exist, but {diag.reason}")
            else:
                print(f"  {diag.place}: no proposal ({diag.reason})")
            if diag.suggestion:
                print(f"    suggestion: {diag.suggestion}")
