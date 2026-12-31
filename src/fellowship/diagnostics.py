"""Explain why a place has no usable proposal (or all are over budget) and what to relax."""

from dataclasses import dataclass
from itertools import combinations
from types import SimpleNamespace

from fellowship.matching import (
    _days,
    _modes,
    _qualities,
    _runs,
    _shared_windows,
    find_proposals,
)
from fellowship.pricing import estimate_proposal, money


@dataclass(frozen=True)
class PlaceExplanation:
    place: str
    status: str  # "no_proposal" or "over_budget"
    reason: str
    suggestion: str | None


def _appear_text(count):
    return "1 proposal appears" if count == 1 else f"{count} proposals appear"


def _fit_budget_text(count):
    return (
        "1 proposal fits the budget"
        if count == 1
        else f"{count} proposals fit the budget"
    )


def _fmt_date(value):
    return f"{value.day:02d}-{value.month:02d}-{value.year:04d}"


def _range_text(low, high):
    return str(low) if low == high else f"{low}..{high}"


def _scoped_trip(trip, place):
    return SimpleNamespace(
        places=[place],
        persons=trip.persons,
        currency=trip.currency,
    )


def _usable_for_place(trip, place):
    scoped = _scoped_trip(trip, place)
    results = []
    for proposal in find_proposals(scoped):
        estimate = estimate_proposal(scoped, proposal)
        if estimate is None and place.stays and place.transports:
            continue
        results.append((proposal, estimate))
    return results


def _person_wishes(person, place_name):
    return [wish for wish in person.wants if wish.place == place_name]


def _eligible_people(trip, place):
    return [
        person for person in trip.persons
        if person.free and (
            not place.requires_visa or place.requires_visa in person.visas
        )
    ]


def _allows_solo(person, place_name):
    return any(
        wish.people is not None and wish.people.min <= 1
        for wish in _person_wishes(person, place_name)
    )


def _max_shared_nights(eligible, place_name):
    best = 0
    for size in range(1, len(eligible) + 1):
        for group in combinations(eligible, size):
            if size == 1 and not _allows_solo(group[0], place_name):
                continue
            for first, last in _shared_windows(group):
                nights = (last - first).days
                if nights > best:
                    best = nights
    return best


def _diagnose_over_budget(trip, place, usable):
    currency = trip.currency or "-"
    estimates = [est for _, est in usable if est is not None]
    best = min(
        estimates,
        key=lambda est: (len(est.overruns), sum(o.amount for o in est.overruns)),
    )
    if len(best.overruns) == 1:
        target_person = best.overruns[0].person
        needed = best.per_person
        fit_count = sum(
            1
            for est in estimates
            if all(
                o.person == target_person and est.per_person <= needed
                for o in est.overruns
            )
        )
        suggestion = (
            f"if {target_person} raises budget to {money(needed)} {currency}, "
            f"{_fit_budget_text(fit_count)}"
        )
    else:
        names = ", ".join(o.person for o in best.overruns)
        suggestion = (
            f"if {names} raise budget to {money(best.per_person)} {currency}, "
            f"1 proposal fits the budget"
        )
    return PlaceExplanation(
        place=place.name,
        status="over_budget",
        reason="every estimate is over budget",
        suggestion=suggestion,
    )


def _try_car_count_relaxation(trip, place):
    for item in place.transports:
        if item.__class__.__name__.lower() != "car" or item.count is None:
            continue
        old_count = item.count
        try:
            item.count = None
            results = _usable_for_place(trip, place)
        finally:
            item.count = old_count
        if results:
            needed = min(
                est.vehicles for _, est in results
                if est is not None and est.vehicles is not None
            )
            return (
                f'if car "{item.name}" increases count to {needed}, '
                f"{_appear_text(len(results))}"
            )
    return None


def _try_visa_relaxation(trip, place):
    if not place.requires_visa:
        return None
    visa = place.requires_visa
    missing = [
        person for person in trip.persons
        if person.free and visa not in person.visas
    ]
    if not missing:
        return None
    for person in missing:
        person.visas.append(visa)
        try:
            results = _usable_for_place(trip, place)
        finally:
            person.visas.pop()
        if results:
            return PlaceExplanation(
                place=place.name,
                status="no_proposal",
                reason="a visa is missing",
                suggestion=(
                    f"if {person.name} gets visa {visa}, "
                    f"{_appear_text(len(results))}"
                ),
            )
    old_visa = place.requires_visa
    try:
        place.requires_visa = None
        results = _usable_for_place(trip, place)
    finally:
        place.requires_visa = old_visa
    if results:
        names = ", ".join(person.name for person in missing)
        verb = "gets" if len(missing) == 1 else "get"
        return PlaceExplanation(
            place=place.name,
            status="no_proposal",
            reason="a visa is missing",
            suggestion=(
                f"if {names} {verb} visa {visa}, "
                f"{_appear_text(len(results))}"
            ),
        )
    return None


def _try_free_window_relaxation(trip, place, eligible):
    for person in eligible:
        for other in eligible:
            if other is person or not other.free:
                continue
            window = other.free[0]
            person.free.append(window)
            try:
                results = _usable_for_place(trip, place)
            finally:
                person.free.pop()
            if results:
                spans = list(_runs(_days(window)))
                if spans:
                    first, last = max(spans, key=lambda span: (span[1] - span[0]).days)
                    return (
                        f"if {person.name} is free {_fmt_date(first)} .. {_fmt_date(last)}, "
                        f"{_appear_text(len(results))}"
                    )
                return (
                    f"if {person.name} overlaps free days with {other.name}, "
                    f"{_appear_text(len(results))}"
                )
    if len(eligible) == 1:
        only = eligible[0]
        wishes = _person_wishes(only, place.name)
        if wishes:
            wish = wishes[0]
            old_people = wish.people
            try:
                wish.people = SimpleNamespace(min=1, max=1)
                results = _usable_for_place(trip, place)
            finally:
                wish.people = old_people
            if results:
                return (
                    f"if {only.name} allows people 1, "
                    f"{_appear_text(len(results))}"
                )
        return f"add another person with free days overlapping {only.name}"
    if not eligible:
        return "add free windows for at least two people"
    return None


def _try_days_relaxation(trip, place, eligible, max_shared_nights):
    if max_shared_nights < 1:
        return None
    for person in eligible:
        for wish in _person_wishes(person, place.name):
            if wish.days is None or wish.days.min <= max_shared_nights:
                continue
            old_min = wish.days.min
            new_min = max_shared_nights
            new_max = wish.days.max
            try:
                wish.days.min = new_min
                results = _usable_for_place(trip, place)
            finally:
                wish.days.min = old_min
            if results:
                return PlaceExplanation(
                    place=place.name,
                    status="no_proposal",
                    reason="days does not fit the shared window",
                    suggestion=(
                        f"if {person.name} changes days to {_range_text(new_min, new_max)}, "
                        f"{_appear_text(len(results))}"
                    ),
                )

    # Check if multiple people together require more days than the shared window.
    too_long = []
    for person in eligible:
        for wish in _person_wishes(person, place.name):
            if wish.days is not None and wish.days.min > max_shared_nights:
                too_long.append((person, wish, wish.days.min))
    if len(too_long) > 1:
        try:
            for _, wish, _ in too_long:
                wish.days.min = max_shared_nights
            results = _usable_for_place(trip, place)
        finally:
            for _, wish, old_min in too_long:
                wish.days.min = old_min
        if results:
            names = ", ".join(person.name for person, _, _ in too_long)
            return PlaceExplanation(
                place=place.name,
                status="no_proposal",
                reason="days does not fit the shared window",
                suggestion=(
                    f"if {names} lower days to {max_shared_nights}, "
                    f"{_appear_text(len(results))}"
                ),
            )
    return None


def _try_quality_or_transport_relaxation(trip, place, eligible):
    available_qualities = _qualities(place)
    available_modes = _modes(place)

    for person in eligible:
        for wish in _person_wishes(person, place.name):
            if wish.quality:
                for quality in available_qualities:
                    if quality in wish.quality:
                        continue
                    wish.quality.append(quality)
                    try:
                        results = _usable_for_place(trip, place)
                    finally:
                        wish.quality.pop()
                    if results:
                        return PlaceExplanation(
                            place=place.name,
                            status="no_proposal",
                            reason="quality or transport leaves no usable finding",
                            suggestion=(
                                f"if {person.name} allows quality {quality}, "
                                f"{_appear_text(len(results))}"
                            ),
                        )
            if wish.transport:
                for mode in available_modes:
                    if mode in wish.transport:
                        continue
                    wish.transport.append(mode)
                    try:
                        results = _usable_for_place(trip, place)
                    finally:
                        wish.transport.pop()
                    if results:
                        return PlaceExplanation(
                            place=place.name,
                            status="no_proposal",
                            reason="quality or transport leaves no usable finding",
                            suggestion=(
                                f"if {person.name} allows transport {mode}, "
                                f"{_appear_text(len(results))}"
                            ),
                        )

    # Check if relaxing all quality or all transport constraints unlocks proposals.
    quality_wishes = [
        (person, wish, list(wish.quality))
        for person in eligible
        for wish in _person_wishes(person, place.name)
        if wish.quality
    ]
    if quality_wishes:
        try:
            for _, wish, _ in quality_wishes:
                wish.quality = []
            results = _usable_for_place(trip, place)
        finally:
            for _, wish, old in quality_wishes:
                wish.quality = old
        if results:
            names = ", ".join(person.name for person, _, _ in quality_wishes)
            return PlaceExplanation(
                place=place.name,
                status="no_proposal",
                reason="quality or transport leaves no usable finding",
                suggestion=(
                    f"if {names} relax quality, {_appear_text(len(results))}"
                ),
            )

    transport_wishes = [
        (person, wish, list(wish.transport))
        for person in eligible
        for wish in _person_wishes(person, place.name)
        if wish.transport
    ]
    if transport_wishes:
        try:
            for _, wish, _ in transport_wishes:
                wish.transport = []
            results = _usable_for_place(trip, place)
        finally:
            for _, wish, old in transport_wishes:
                wish.transport = old
        if results:
            names = ", ".join(person.name for person, _, _ in transport_wishes)
            return PlaceExplanation(
                place=place.name,
                status="no_proposal",
                reason="quality or transport leaves no usable finding",
                suggestion=(
                    f"if {names} relax transport, {_appear_text(len(results))}"
                ),
            )

    return None


def _try_social_relaxation(trip, place, eligible):
    # 1. Dropping a refuses entry
    for person in eligible:
        for idx, entry in enumerate(list(person.refuses)):
            if entry.place != place.name:
                continue
            removed = person.refuses.pop(idx)
            try:
                results = _usable_for_place(trip, place)
            finally:
                person.refuses.insert(idx, removed)
            if results:
                if entry.if_going:
                    others = ", ".join(entry.if_going)
                    suggestion = (
                        f"if {person.name} drops refuses (if_going {others}) for {place.name}, "
                        f"{_appear_text(len(results))}"
                    )
                else:
                    suggestion = (
                        f"if {person.name} drops refuses for {place.name}, "
                        f"{_appear_text(len(results))}"
                    )
                return PlaceExplanation(
                    place=place.name,
                    status="no_proposal",
                    reason="refuses, only_if, or without removes every group",
                    suggestion=suggestion,
                )

    # 2. Dropping a single person from without
    for person in eligible:
        for wish in _person_wishes(person, place.name):
            for idx, other in enumerate(list(wish.without)):
                wish.without.pop(idx)
                try:
                    results = _usable_for_place(trip, place)
                finally:
                    wish.without.insert(idx, other)
                if results:
                    return PlaceExplanation(
                        place=place.name,
                        status="no_proposal",
                        reason="refuses, only_if, or without removes every group",
                        suggestion=(
                            f"if {person.name} drops without {other}, "
                            f"{_appear_text(len(results))}"
                        ),
                    )

    # 3. Relaxing only_if
    for person in eligible:
        for wish in _person_wishes(person, place.name):
            if wish.only_if is None:
                continue
            old_only_if = wish.only_if
            try:
                wish.only_if = None
                results = _usable_for_place(trip, place)
            finally:
                wish.only_if = old_only_if
            if results:
                return PlaceExplanation(
                    place=place.name,
                    status="no_proposal",
                    reason="refuses, only_if, or without removes every group",
                    suggestion=(
                        f"if {person.name} relaxes only_if, "
                        f"{_appear_text(len(results))}"
                    ),
                )

    # 4. Dropping with partner
    for person in eligible:
        for wish in _person_wishes(person, place.name):
            if not wish.with_partner:
                continue
            try:
                wish.with_partner = False
                results = _usable_for_place(trip, place)
            finally:
                wish.with_partner = True
            if results:
                return PlaceExplanation(
                    place=place.name,
                    status="no_proposal",
                    reason="refuses, only_if, or without removes every group",
                    suggestion=(
                        f"if {person.name} drops with partner, "
                        f"{_appear_text(len(results))}"
                    ),
                )

    # 5. Relaxing people range
    for person in eligible:
        for wish in _person_wishes(person, place.name):
            if wish.people is None:
                continue
            old_people = wish.people
            try:
                wish.people = SimpleNamespace(min=1, max=len(eligible))
                results = _usable_for_place(trip, place)
            finally:
                wish.people = old_people
            if results:
                sizes = sorted({len(p.people) for p, _ in results})
                new_min = min(old_people.min, sizes[0])
                new_max = max(old_people.max, sizes[-1])
                return PlaceExplanation(
                    place=place.name,
                    status="no_proposal",
                    reason="refuses, only_if, or without removes every group",
                    suggestion=(
                        f"if {person.name} changes people to {_range_text(new_min, new_max)}, "
                        f"{_appear_text(len(results))}"
                    ),
                )

    # 6. Multiple simultaneous social/refusal constraints
    saved_refuses = [(person, list(person.refuses)) for person in eligible]
    saved_wishes = [
        (wish, wish.only_if, list(wish.without), wish.with_partner, wish.people)
        for person in eligible
        for wish in _person_wishes(person, place.name)
    ]
    try:
        for person, entries in saved_refuses:
            person.refuses = [e for e in entries if e.place != place.name]
        for wish, _, _, _, _ in saved_wishes:
            wish.only_if = None
            wish.without = []
            wish.with_partner = False
            wish.people = None
        results = _usable_for_place(trip, place)
    finally:
        for person, entries in saved_refuses:
            person.refuses = entries
        for wish, old_only_if, old_without, old_partner, old_people in saved_wishes:
            wish.only_if = old_only_if
            wish.without = old_without
            wish.with_partner = old_partner
            wish.people = old_people
    if results:
        return PlaceExplanation(
            place=place.name,
            status="no_proposal",
            reason="refuses, only_if, or without removes every group",
            suggestion=(
                f"if conflicting refuses/only_if/without rules are relaxed, "
                f"{_appear_text(len(results))}"
            ),
        )

    return None


def _try_dates_or_seasons_relaxation(trip, place, eligible):
    for person in eligible:
        for wish in _person_wishes(person, place.name):
            if wish.dates is not None:
                old_dates = wish.dates
                try:
                    wish.dates = None
                    results = _usable_for_place(trip, place)
                finally:
                    wish.dates = old_dates
                if results:
                    return PlaceExplanation(
                        place=place.name,
                        status="no_proposal",
                        reason="dates or seasons does not fit the shared window",
                        suggestion=(
                            f"if {person.name} relaxes dates, "
                            f"{_appear_text(len(results))}"
                        ),
                    )
            if wish.seasons:
                old_seasons = list(wish.seasons)
                try:
                    wish.seasons = []
                    results = _usable_for_place(trip, place)
                finally:
                    wish.seasons = old_seasons
                if results:
                    return PlaceExplanation(
                        place=place.name,
                        status="no_proposal",
                        reason="dates or seasons does not fit the shared window",
                        suggestion=(
                            f"if {person.name} relaxes seasons, "
                            f"{_appear_text(len(results))}"
                        ),
                    )
    return None


def diagnose_place(trip, place, usable=None):
    """Return a PlaceExplanation if a place has no usable proposal or all exceed budget."""
    if usable is None:
        usable = _usable_for_place(trip, place)

    if usable:
        estimates = [est for _, est in usable if est is not None]
        if estimates and all(est.overruns for est in estimates):
            return _diagnose_over_budget(trip, place, usable)
        return None

    # Check if find_proposals succeeded, meaning pricing filtered everything out
    # (e.g. car seats/count too small for the group).
    scoped = _scoped_trip(trip, place)
    raw_proposals = list(find_proposals(scoped))
    if raw_proposals and place.stays and place.transports:
        suggestion = _try_car_count_relaxation(trip, place)
        if suggestion is None:
            qt = _try_quality_or_transport_relaxation(
                trip, place, _eligible_people(trip, place)
            )
            if qt is not None:
                return qt
        return PlaceExplanation(
            place=place.name,
            status="no_proposal",
            reason="quality or transport leaves no usable finding",
            suggestion=suggestion,
        )

    visa_diag = _try_visa_relaxation(trip, place)
    if visa_diag is not None:
        return visa_diag

    eligible = _eligible_people(trip, place)
    max_shared_nights = _max_shared_nights(eligible, place.name)
    if max_shared_nights < 1:
        return PlaceExplanation(
            place=place.name,
            status="no_proposal",
            reason="no shared free window long enough",
            suggestion=_try_free_window_relaxation(trip, place, eligible),
        )

    for checker in (
        lambda: _try_days_relaxation(trip, place, eligible, max_shared_nights),
        lambda: _try_quality_or_transport_relaxation(trip, place, eligible),
        lambda: _try_social_relaxation(trip, place, eligible),
        lambda: _try_dates_or_seasons_relaxation(trip, place, eligible),
    ):
        result = checker()
        if result is not None:
            return result

    return PlaceExplanation(
        place=place.name,
        status="no_proposal",
        reason="combined constraints remove every group",
        suggestion=None,
    )
