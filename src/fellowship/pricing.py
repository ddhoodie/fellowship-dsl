"""Price valid trip proposals using the findings recorded on each place."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from fellowship.matching import Proposal, _wish_matches, find_proposals


def _decimal(value):
    return Decimal(str(value))


def money(value):
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


@dataclass(frozen=True)
class BudgetOverrun:
    person: str
    budget: Decimal
    amount: Decimal


@dataclass(frozen=True)
class Estimate:
    proposal: Proposal
    stay: str
    stay_fits_difference: int
    stay_candidates: tuple[str, ...]
    transport: str
    transport_candidates: tuple[str, ...]
    vehicles: int | None
    per_person: Decimal
    overruns: tuple[BudgetOverrun, ...]
    ticket_days_difference: int | None = None


def _stay_sample(place, size, quality):
    stays = [stay for stay in place.stays if stay.quality == quality]
    if not stays:
        return None

    def unit_price(stay):
        if stay.price_per_night is not None:
            return _decimal(stay.price_per_night) / stay.fits
        return _decimal(stay.price_per_night_per_person)

    distance = min(abs(stay.fits - size) for stay in stays)
    nearest = [stay for stay in stays if abs(stay.fits - size) == distance]
    chosen = min(nearest, key=unit_price)
    return chosen, tuple(stay.name for stay in nearest), unit_price(chosen)


def _transport_sample(place, proposal):
    mode = proposal.transport
    options = [
        item for item in place.transports
        if item.__class__.__name__.lower() == mode
    ]
    if not options:
        return None

    if mode == "car":
        eligible = []
        size = len(proposal.people)
        for car in options:
            vehicles = (size + car.seats - 1) // car.seats
            if car.count is not None and vehicles > car.count:
                continue
            full_price = (
                _decimal(car.price) if car.price is not None
                else _decimal(car.price_per_person) * car.seats
            )
            eligible.append((car, vehicles, full_price * vehicles / size))
        if not eligible:
            return None
        chosen, vehicles, price = min(eligible, key=lambda item: item[2])
        return chosen.name, tuple(car.name for car, _, _ in eligible), vehicles, price, None

    def departure(ticket):
        value = ticket.departs
        return date(int(value.year), int(value.month), int(value.day))

    def ticket_price(ticket):
        price = _decimal(ticket.price_per_person)
        return price / 2 if ticket.way == "return" else price

    distance = min(abs((departure(ticket) - proposal.departure).days) for ticket in options)
    nearest = [
        ticket for ticket in options
        if abs((departure(ticket) - proposal.departure).days) == distance
    ]
    chosen = min(nearest, key=ticket_price)
    return (
        chosen.name, tuple(ticket.name for ticket in nearest), None,
        ticket_price(chosen), distance,
    )


def estimate_proposal(trip, proposal):
    place = next(place for place in trip.places if place.name == proposal.place)
    if not place.stays or not place.transports:
        return None

    sample = _stay_sample(place, len(proposal.people), proposal.quality)
    transport = _transport_sample(place, proposal)
    if sample is None or transport is None:
        return None

    stay, stay_candidates, nightly_per_person = sample
    (
        transport_name,
        transport_candidates,
        vehicles,
        travel_per_person,
        ticket_days_difference,
    ) = transport
    per_person = nightly_per_person * proposal.nights + travel_per_person
    names = set(proposal.people)
    overruns = []
    for person in trip.persons:
        if person.name not in names:
            continue
        budgets = [
            _decimal(wish.budget)
            for wish in person.wants
            if wish.place == proposal.place
            and wish.budget is not None
            and _wish_matches(
                wish, person, names, proposal.departure,
                proposal.return_date, proposal.transport, proposal.quality,
            )
        ]
        if budgets and per_person > min(budgets):
            budget = min(budgets)
            overruns.append(BudgetOverrun(person.name, budget, per_person - budget))

    return Estimate(
        proposal=proposal,
        stay=stay.name,
        stay_fits_difference=stay.fits - len(proposal.people),
        stay_candidates=stay_candidates,
        transport=transport_name,
        transport_candidates=transport_candidates,
        vehicles=vehicles,
        per_person=per_person,
        overruns=tuple(overruns),
        ticket_days_difference=ticket_days_difference,
    )


def find_estimates(trip):
    """Yield priced proposals, skipping modes without an eligible finding."""
    for proposal in find_proposals(trip):
        estimate = estimate_proposal(trip, proposal)
        if estimate is not None:
            yield estimate
