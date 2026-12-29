import unittest
from contextlib import redirect_stdout
from io import StringIO

from fellowship import fellowship_language
from fellowship.diagnostics import diagnose_place
from fellowship.generator import cena_generator


BASIC_PLACE = '''
place budva {
    stays { stay "Room" { quality medium fits 2 price_per_night 40 } }
    transports { car "Car" { seats 4 price 40 } }
}
'''


def load_trip(contents):
    return fellowship_language.metamodel().model_from_str(
        f'trip "Test" {{ currency eur {contents} }}'
    )


def run_cena(trip):
    output = StringIO()
    with redirect_stdout(output):
        cena_generator.generator(None, trip, None, False, False)
    return output.getvalue()


class DiagnosticsTests(unittest.TestCase):
    def test_no_shared_free_window_long_enough(self):
        trip = load_trip(
            BASIC_PLACE
            + "person ana { free 01-07-2026 .. 05-07-2026 } "
            + "person marko { free 10-07-2026 .. 15-07-2026 }"
        )
        out = run_cena(trip)
        self.assertIn("budva: no proposal (no shared free window long enough)", out)
        self.assertIn("suggestion: if ana is free 10-07-2026 .. 15-07-2026,", out)

    def test_days_does_not_fit_shared_window(self):
        trip = load_trip(
            BASIC_PLACE
            + "person ana { free 01-07-2026 .. 05-07-2026 "
            + "wants budva { days 5..10 } } "
            + "person marko { free 01-07-2026 .. 05-07-2026 }"
        )
        out = run_cena(trip)
        self.assertIn("budva: no proposal (days does not fit the shared window)", out)
        self.assertIn("suggestion: if ana changes days to 4..10, 1 proposal appears", out)
        # Ensure original model was not mutated
        self.assertEqual(trip.persons[0].wants[0].days.min, 5)
        self.assertEqual(trip.persons[0].wants[0].days.max, 10)

    def test_missing_visa(self):
        trip = load_trip(
            '''
            place budva {
                requires_visa schengen
                stays { stay "Room" { quality medium fits 2 price_per_night 40 } }
                transports { car "Car" { seats 4 price 40 } }
            }
            person ana { visas [schengen] free 01-07-2026 .. 03-07-2026 }
            person marko { free 01-07-2026 .. 03-07-2026 }
            '''
        )
        out = run_cena(trip)
        self.assertIn("budva: no proposal (a visa is missing)", out)
        self.assertIn("suggestion: if marko gets visa schengen, 3 proposals appear", out)
        self.assertEqual(trip.persons[1].visas, [])

    def test_refuses_without_or_only_if_removes_every_group(self):
        trip = load_trip(
            BASIC_PLACE
            + "person ana { free 01-07-2026 .. 03-07-2026 "
            + "wants budva { only_if marko } } "
            + "person marko { free 01-07-2026 .. 03-07-2026 "
            + "refuses { budva { if_going ana } } }"
        )
        out = run_cena(trip)
        self.assertIn(
            "budva: no proposal (refuses, only_if, or without removes every group)",
            out,
        )
        self.assertIn("suggestion: if marko drops refuses (if_going ana) for budva,", out)

    def test_quality_or_transport_leaves_no_usable_finding(self):
        trip = load_trip(
            BASIC_PLACE
            + "person ana { free 01-07-2026 .. 03-07-2026 "
            + "wants budva { quality high } } "
            + "person marko { free 01-07-2026 .. 03-07-2026 }"
        )
        out = run_cena(trip)
        self.assertIn(
            "budva: no proposal (quality or transport leaves no usable finding)",
            out,
        )
        self.assertIn("suggestion: if ana allows quality medium, 3 proposals appear", out)

    def test_insufficient_car_count_leaves_no_usable_finding(self):
        trip = load_trip(
            '''
            place budva {
                stays { stay "Room" { quality medium fits 3 price_per_night 30 } }
                transports { car "Small" { seats 2 price 20 count 1 } }
            }
            person ana { free 01-07-2026 .. 02-07-2026
                wants budva { people 3 } }
            person marko { free 01-07-2026 .. 02-07-2026
                wants budva { people 3 } }
            person petar { free 01-07-2026 .. 02-07-2026
                wants budva { people 3 } }
            '''
        )
        out = run_cena(trip)
        self.assertIn(
            "budva: no proposal (quality or transport leaves no usable finding)",
            out,
        )
        self.assertIn('if car "Small" increases count to 2, 1 proposal appears', out)

    def test_all_proposals_over_budget_reported_separately_from_no_group(self):
        trip = load_trip(
            BASIC_PLACE
            + "person ana { free 01-07-2026 .. 02-07-2026 "
            + "wants budva { budget 25 } } "
            + "person marko { free 01-07-2026 .. 02-07-2026 }"
        )
        out = run_cena(trip)
        self.assertIn("budva: ana (over budget by 15.00 eur), marko", out)
        self.assertIn("budva: proposals exist, but every estimate is over budget", out)
        self.assertIn("if ana raises budget to 40.00 eur, 1 proposal fits the budget", out)
        self.assertNotIn("budva: no proposal", out)

    def test_far_nearest_ticket_date_prints_day_difference(self):
        trip = load_trip(
            '''
            place budva {
                stays { stay "Room" { quality medium fits 2 price_per_night 20 } }
                transports {
                    flight "July 10" { way return departs 10-07-2026
                        returns 17-07-2026 price_per_person 80 }
                }
            }
            person ana { free 25-07-2026 .. 26-07-2026 }
            person marko { free 25-07-2026 .. 26-07-2026 }
            '''
        )
        out = run_cena(trip)
        self.assertIn("ticket_date_diff=15d", out)

    def test_near_ticket_date_omits_day_difference(self):
        trip = load_trip(
            '''
            place budva {
                stays { stay "Room" { quality medium fits 2 price_per_night 20 } }
                transports {
                    flight "July 10" { way return departs 10-07-2026
                        returns 17-07-2026 price_per_person 80 }
                }
            }
            person ana { free 12-07-2026 .. 13-07-2026 }
            person marko { free 12-07-2026 .. 13-07-2026 }
            '''
        )
        out = run_cena(trip)
        self.assertNotIn("ticket_date_diff=", out)

    def test_diagnose_place_returns_none_when_within_budget_proposal_exists(self):
        trip = load_trip(
            BASIC_PLACE
            + "person ana { free 01-07-2026 .. 02-07-2026 } "
            + "person marko { free 01-07-2026 .. 02-07-2026 }"
        )
        self.assertIsNone(diagnose_place(trip, trip.places[0]))


if __name__ == "__main__":
    unittest.main()
