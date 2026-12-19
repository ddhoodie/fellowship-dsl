import unittest
from contextlib import redirect_stdout
from datetime import date
from decimal import Decimal
from io import StringIO

from fellowship import fellowship_language
from fellowship.generator import cena_generator
from fellowship.matching import Proposal
from fellowship.pricing import estimate_proposal, find_estimates


def model(contents):
    return fellowship_language.metamodel().model_from_str(
        f'trip "Test" {{ currency eur {contents} }}'
    )


def proposal(people, mode="car", departure=date(2026, 7, 10), nights=2,
             quality="medium"):
    from datetime import timedelta

    return Proposal(
        "budva", people, departure, departure + timedelta(days=nights),
        mode, quality,
    )


class PricingTests(unittest.TestCase):
    def test_exact_stay_capacity_beats_cheaper_neighbor(self):
        trip = model('''
            place budva {
                stays {
                    stay "Near" { quality medium fits 4 price_per_night_per_person 20 }
                    stay "Exact" { quality medium fits 3 price_per_night 300 }
                }
                transports { car "Car" { seats 3 price 30 } }
            }
        ''')
        estimate = estimate_proposal(trip, proposal(("ana", "marko", "petar")))
        self.assertEqual(estimate.stay, "Exact")
        self.assertEqual(estimate.stay_fits_difference, 0)
        self.assertEqual(estimate.per_person, Decimal("210"))

    def test_equally_close_stays_record_both_and_choose_cheaper(self):
        trip = model('''
            place budva {
                stays {
                    stay "Small" { quality medium fits 2 price_per_night 100 }
                    stay "Large" { quality medium fits 4 price_per_night_per_person 20 }
                }
                transports { car "Car" { seats 3 price 30 } }
            }
        ''')
        estimate = estimate_proposal(trip, proposal(("ana", "marko", "petar")))
        self.assertEqual(estimate.stay, "Large")
        self.assertEqual(estimate.stay_candidates, ("Small", "Large"))
        self.assertEqual(estimate.stay_fits_difference, 1)
        self.assertEqual(estimate.per_person, Decimal("50"))

    def test_car_capacity_count_and_full_vehicle_price(self):
        trip = model('''
            place budva {
                stays { stay "Room" { quality medium fits 5 price_per_night 50 } }
                transports {
                    car "Too few" { seats 2 price 100 count 2 }
                    car "Two cars" { seats 4 price_per_person 25 count 2 }
                    car "Van" { seats 5 price 300 }
                }
            }
        ''')
        estimate = estimate_proposal(
            trip, proposal(("a", "b", "c", "d", "e"))
        )
        self.assertEqual(estimate.transport, "Two cars")
        self.assertEqual(estimate.vehicles, 2)
        self.assertEqual(estimate.per_person, Decimal("60"))

    def test_tickets_use_nearest_departure_and_return_half_price(self):
        trip = model('''
            place budva {
                stays { stay "Room" { quality medium fits 2 price_per_night 20 } }
                transports {
                    flight "July 10" { way return departs 10-07-2026
                        returns 17-07-2026 price_per_person 100 }
                    flight "July 20" { way return departs 20-07-2026
                        returns 27-07-2026 price_per_person 40 }
                    bus "Expensive" { way oneway departs 10-07-2026
                        price_per_person 30 }
                    bus "Cheap" { way oneway departs 10-07-2026
                        price_per_person 25 }
                }
            }
        ''')
        first = estimate_proposal(
            trip, proposal(("ana", "marko"), "flight", date(2026, 7, 12))
        )
        later = estimate_proposal(
            trip, proposal(("ana", "marko"), "flight", date(2026, 7, 19))
        )
        bus = estimate_proposal(
            trip, proposal(("ana", "marko"), "bus", date(2026, 7, 12))
        )
        self.assertEqual((first.transport, first.per_person), ("July 10", Decimal("70")))
        self.assertEqual((later.transport, later.per_person), ("July 20", Decimal("40")))
        self.assertEqual(bus.transport, "Cheap")
        self.assertEqual(bus.transport_candidates, ("Expensive", "Cheap"))
        self.assertEqual(bus.per_person, Decimal("45"))

    def test_budget_overrun_is_reported_without_dropping_plan(self):
        trip = model('''
            place budva {
                stays { stay "Room" { quality medium fits 2 price_per_night 20 } }
                transports { car "Car" { seats 2 price 40 } }
            }
            person ana { free 10-07-2026 .. 11-07-2026
                wants budva { days 1 budget 20 } }
            person marko { free 10-07-2026 .. 11-07-2026 }
        ''')
        estimate = estimate_proposal(trip, proposal(("ana", "marko"), nights=1))
        self.assertEqual(estimate.per_person, Decimal("30"))
        self.assertEqual(estimate.overruns[0].person, "ana")
        self.assertEqual(estimate.overruns[0].amount, Decimal("10"))
        output = StringIO()
        with redirect_stdout(output):
            cena_generator.generator(None, trip, None, False, False)
        self.assertIn("ana (over budget by 10.00 eur)", output.getvalue())
        self.assertIn('stay_sample="Room"', output.getvalue())
        self.assertIn('transport_sample="Car"', output.getvalue())
        self.assertIn("per_person=30.00 eur", output.getvalue())

    def test_days_range_produces_cost_for_each_accepted_night_count(self):
        trip = model('''
            place budva {
                stays { stay "Room" { quality medium fits 2 price_per_night 20 } }
                transports { car "Car" { seats 2 price 40 } }
            }
            person ana { free 10-07-2026 .. 12-07-2026
                wants budva { days 1..2 } }
            person marko { free 10-07-2026 .. 12-07-2026 }
        ''')
        costs = {(item.proposal.nights, item.per_person) for item in find_estimates(trip)}
        self.assertEqual(costs, {(1, Decimal("30")), (2, Decimal("40"))})

    def test_missing_findings_and_insufficient_cars_have_no_estimate(self):
        empty = model("place budva {}")
        self.assertIsNone(estimate_proposal(empty, proposal(("ana", "marko"))))
        limited = model('''
            place budva {
                stays { stay "Room" { quality medium fits 3 price_per_night 30 } }
                transports { car "Car" { seats 2 price 20 count 1 } }
            }
        ''')
        self.assertIsNone(
            estimate_proposal(limited, proposal(("ana", "marko", "petar")))
        )


if __name__ == "__main__":
    unittest.main()
