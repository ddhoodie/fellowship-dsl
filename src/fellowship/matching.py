"""Find trip proposals that satisfy the people and calendar rules."""

from dataclasses import dataclass
from datetime import date, timedelta
from itertools import combinations, product

from fellowship import _expand_period_spec


@dataclass(frozen=True)
class Proposal:
    place: str
    people: tuple[str, ...]
    departure: date
    return_date: date
    transport: str
    quality: str

    @property
    def nights(self):
        return (self.return_date - self.departure).days


def _days(window):
    days = _expand_period_spec(window.periods)
    removed = set()
    restored = set()
    for exception in window.excepts:
        exception_days = _expand_period_spec(exception.periods, days)
        removed.update(exception_days)
        for keep in exception.keeps:
            restored.update(_expand_period_spec(keep.periods, exception_days))
    return days - removed | restored


def _runs(days):
    """Return continuous spans without joining separate free blocks."""
    ordered = sorted(days)
    if not ordered:
        return
    start = previous = ordered[0]
    for day in ordered[1:]:
        if day > previous + timedelta(days=1):
            yield start, previous
            start = day
        previous = day
    yield start, previous


def _shared_windows(group):
    choices = [person.free for person in group]
    if any(not windows for windows in choices):
        return
    seen = set()
    for windows in product(*choices):
        common = set.intersection(*(_days(window) for window in windows))
        for span in _runs(common):
            if span not in seen:
                seen.add(span)
                yield span


def _span_days(start, end):
    day = start
    while day <= end:
        yield day
        day += timedelta(days=1)


def _in_dates(window, start, end):
    allowed = _days(window)
    return all(day in allowed for day in _span_days(start, end))


def _in_season(day, season):
    month, number = day.month, day.day
    if season == "winter":
        return month in (12, 1, 2)
    if season == "spring":
        return (month, number) >= (3, 1) and (month, number) <= (6, 30)
    if season == "summer":
        return (month, number) >= (6, 15) and (month, number) <= (9, 15)
    return (month, number) >= (9, 1) and (month, number) <= (10, 31)


def _in_seasons(seasons, start, end):
    return all(
        any(_in_season(day, season) for season in seasons)
        for day in _span_days(start, end)
    )


def _only_if(expr, names):
    return any(
        all(
            _only_if(factor.expr, names)
            if factor.expr is not None else factor.person in names
            for factor in term.factors
        )
        for term in expr.terms
    )


def _wish_matches(wish, person, names, start, end, mode, quality):
    size = len(names)
    if wish.people is None:
        if size < 2:
            return False
    elif not wish.people.min <= size <= wish.people.max:
        return False
    if wish.with_partner and person.partner not in names:
        return False
    if wish.only_if is not None and not _only_if(wish.only_if, names):
        return False
    if names.intersection(wish.without):
        return False
    if wish.days is not None and not wish.days.min <= (end - start).days <= wish.days.max:
        return False
    if wish.dates is not None and not _in_dates(wish.dates, start, end):
        return False
    if wish.seasons and not _in_seasons(wish.seasons, start, end):
        return False
    if wish.transport and mode not in wish.transport:
        return False
    if wish.quality and quality not in wish.quality:
        return False
    return True


def _refused(entry, names, start, end, mode):
    return (
        (not entry.if_going or bool(names.intersection(entry.if_going)))
        and (not entry.transport or mode in entry.transport)
        and (not entry.seasons or _in_seasons(entry.seasons, start, end))
        and (entry.dates is None or _in_dates(entry.dates, start, end))
    )


def _person_matches(person, place, names, start, end, mode, quality):
    wishes = [wish for wish in person.wants if wish.place == place.name]
    if wishes:
        if not any(
            _wish_matches(wish, person, names, start, end, mode, quality)
            for wish in wishes
        ):
            return False
    elif len(names) < 2:
        return False

    return not any(
        entry.place == place.name and _refused(entry, names, start, end, mode)
        for entry in person.refuses
    )


def _modes(place):
    return sorted({item.__class__.__name__.lower() for item in place.transports}) or [
        "bus", "car", "flight"
    ]


def _qualities(place):
    return sorted({stay.quality for stay in place.stays}) or [
        "high", "low", "medium"
    ]


def find_proposals(trip):
    """Yield all valid group, date, transport, and quality combinations."""
    for place in trip.places:
        modes = _modes(place)
        qualities = _qualities(place)
        eligible = [
            person for person in trip.persons
            if person.free and (
                not place.requires_visa or place.requires_visa in person.visas
            )
        ]
        for size in range(1, len(eligible) + 1):
            for group in combinations(eligible, size):
                names = frozenset(person.name for person in group)
                seen = set()
                for first, last in _shared_windows(group):
                    for start in _span_days(first, last):
                        for end in _span_days(start + timedelta(days=1), last):
                            for mode in modes:
                                for quality in qualities:
                                    if all(
                                        _person_matches(
                                            person, place, names, start, end,
                                            mode, quality,
                                        )
                                        for person in group
                                    ):
                                        proposal = Proposal(
                                            place.name, tuple(sorted(names)),
                                            start, end, mode, quality,
                                        )
                                        if proposal not in seen:
                                            seen.add(proposal)
                                            yield proposal
