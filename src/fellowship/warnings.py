"""Non-fatal warnings for trip setups that are unlikely to yield a proposal."""

from datetime import date, timedelta
from types import SimpleNamespace

from fellowship.matching import _days, _in_season, _runs, find_proposals


FAR_TICKET_DAYS = 7


def _date(value):
    return date(int(value.year), int(value.month), int(value.day))


def _free_days(person):
    return set().union(*(_days(window) for window in person.free))


def _longest_free_run(person):
    return max(
        ((end - start).days for window in person.free
         for start, end in _runs(_days(window))),
        default=0,
    )


def _windows_touch(first, second):
    first_days, second_days = _days(first), _days(second)
    return any(
        day in second_days or day + timedelta(days=1) in second_days
        for day in first_days
    )


def _car_capacity_warning(trip, place):
    cars = [item for item in place.transports if item.__class__.__name__ == "Car"]
    if not cars or any(car.count is None for car in cars):
        return False
    capacity = max(car.seats * car.count for car in cars)
    scoped = SimpleNamespace(places=[place], persons=trip.persons)
    oversized_group = False
    for proposal in find_proposals(scoped):
        if proposal.transport != "car":
            continue
        if len(proposal.people) <= capacity:
            return False
        oversized_group = True
    return oversized_group


def trip_warnings(trip):
    """Return contextual warnings without changing the parsed model."""
    warnings = []
    free_days = {person.name: _free_days(person) for person in trip.persons}

    for place in trip.places:
        if place.requires_visa and not any(
            place.requires_visa in person.visas for person in trip.persons
        ):
            warnings.append(
                f"place {place.name} requires visa {place.requires_visa}, "
                "but no person has it"
            )
        if bool(place.stays) != bool(place.transports):
            missing = "transports" if place.stays else "stays"
            warnings.append(f"place {place.name} has no {missing}")

        available_qualities = {stay.quality for stay in place.stays}
        available_modes = {
            item.__class__.__name__.lower() for item in place.transports
        }
        for person in trip.persons:
            for wish in person.wants:
                if wish.place != place.name:
                    continue
                if wish.quality and place.stays and not available_qualities.intersection(wish.quality):
                    warnings.append(
                        f"person {person.name} wants {place.name} with quality "
                        f"{', '.join(wish.quality)}, but the place has none"
                    )
                if wish.transport and place.transports and not available_modes.intersection(wish.transport):
                    warnings.append(
                        f"person {person.name} wants {place.name} by "
                        f"{', '.join(wish.transport)}, but the place has none"
                    )

        if _car_capacity_warning(trip, place):
            warnings.append(
                f"place {place.name}: no allowed group fits the available cars "
                "(seats or count)"
            )

        for ticket in place.transports:
            if ticket.__class__.__name__ not in ("Flight", "Bus"):
                continue
            departure = _date(ticket.departs)
            if any(free_days.values()) and all(
                abs((departure - day).days) >= FAR_TICKET_DAYS
                for days in free_days.values() for day in days
            ):
                warnings.append(
                    f'{ticket.__class__.__name__.lower()} "{ticket.name}" for '
                    f"{place.name} departs at least {FAR_TICKET_DAYS} days "
                    "from every person's free days"
                )

    for person in trip.persons:
        days = free_days[person.name]
        for index, first in enumerate(person.free):
            if any(_windows_touch(first, other) for other in person.free[index + 1:]):
                warnings.append(
                    f"person {person.name} has free windows that overlap or touch"
                )
                break

        for wish in person.wants:
            if wish.dates is not None:
                dates = _days(wish.dates)
                if not dates.intersection(days):
                    warnings.append(
                        f"person {person.name} wants {wish.place}: dates do not "
                        "overlap free days"
                    )
            else:
                dates = days
            if wish.days is not None and wish.days.min > _longest_free_run(person):
                warnings.append(
                    f"person {person.name} wants {wish.place}: days "
                    f"{wish.days.min} exceeds the longest free window"
                )
            if wish.seasons and not any(
                any(_in_season(day, season) for season in wish.seasons)
                for day in dates.intersection(days)
            ):
                warnings.append(
                    f"person {person.name} wants {wish.place}: seasons do not "
                    "overlap dates or free days"
                )
            if wish.people is not None and wish.people.min > len(trip.persons):
                warnings.append(
                    f"person {person.name} wants {wish.place}: people "
                    f"{wish.people.min} exceeds {len(trip.persons)} persons in the trip"
                )

    return warnings
