import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from fellowship import fellowship_language
from fellowship.generator import cena_generator
from fellowship.warnings import trip_warnings


def load_trip(body):
    return fellowship_language.metamodel().model_from_str(
        f'trip "Warnings" {{ currency eur {body} }}'
    )


def warning_text(body):
    model = load_trip(body)
    return "\n".join(trip_warnings(model))


class WarningTests(unittest.TestCase):
    def test_warnings_precede_existing_output_and_model_still_loads(self):
        model = load_trip('place budva { requires_visa schengen } person ana {}')
        output = StringIO()
        with redirect_stdout(output):
            cena_generator.generator(None, model, None, False, False)
        self.assertTrue(output.getvalue().startswith("warnings:\n"))
        self.assertIn("no person has it", output.getvalue())
        self.assertIn("\ntrip: Warnings\n", output.getvalue())

    def test_date_days_season_and_group_size_warnings(self):
        text = warning_text('''
            place budva {}
            person ana {
                free 01-07-2026 .. 03-07-2026
                wants budva {
                    dates 10-07-2026 .. 12-07-2026
                    days 5
                    seasons winter
                    people 3
                }
            }
            person marko { free 01-07-2026 .. 03-07-2026 }
        ''')
        for phrase in (
            "dates do not overlap free days",
            "exceeds the longest free window",
            "seasons do not overlap dates or free days",
            "exceeds 2 persons in the trip",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_unavailable_quality_transport_and_incomplete_place(self):
        text = warning_text('''
            place budva {
                stays { stay "Room" { quality low fits 2 price_per_night 40 } }
                transports { bus "Bus" { way oneway departs 01-07-2026 price_per_person 20 } }
            }
            place kotor {
                stays { stay "Room" { quality medium fits 2 price_per_night 40 } }
            }
            person ana { free 01-07-2026 .. 03-07-2026
                wants budva { quality high transport car } }
            person marko { free 01-07-2026 .. 03-07-2026 }
        ''')
        self.assertIn("quality high, but the place has none", text)
        self.assertIn("by car, but the place has none", text)
        self.assertIn("place kotor has no transports", text)

    def test_far_ticket_and_car_capacity(self):
        text = warning_text('''
            place budva {
                stays { stay "Room" { quality medium fits 3 price_per_night 30 } }
                transports {
                    flight "Early" { way oneway departs 01-06-2026 price_per_person 20 }
                    car "Small" { seats 2 count 1 price 30 }
                }
            }
            person ana { free 01-07-2026 .. 02-07-2026 wants budva { people 3 } }
            person marko { free 01-07-2026 .. 02-07-2026 wants budva { people 3 } }
            person petar { free 01-07-2026 .. 02-07-2026 wants budva { people 3 } }
        ''')
        self.assertIn("departs at least 7 days", text)
        self.assertIn("no allowed group fits the available cars", text)

    def test_touching_free_windows_and_no_false_positive_for_separate_ones(self):
        touching = warning_text('''person ana {
            free 01-07-2026 .. 03-07-2026
            free 04-07-2026 .. 06-07-2026
        }''')
        separate = warning_text('''person ana {
            free 01-07-2026 .. 03-07-2026
            free 05-07-2026 .. 06-07-2026
        }''')
        self.assertIn("free windows that overlap or touch", touching)
        self.assertNotIn("free windows that overlap or touch", separate)

    def test_example_trip_remains_loadable(self):
        model = fellowship_language.metamodel().model_from_file(
            Path("examples/leto.fellas")
        )
        self.assertEqual(model.name, "Leto 2026")
        self.assertIsInstance(trip_warnings(model), list)


if __name__ == "__main__":
    unittest.main()
