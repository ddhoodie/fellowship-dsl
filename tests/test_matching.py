import unittest
from contextlib import redirect_stdout
from datetime import date
from io import StringIO

from fellowship import fellowship_language
from fellowship.generator import cena_generator
from fellowship.matching import find_proposals


CAR_AND_STAY = '''
place budva {
    stays { stay "Room" { quality medium fits 3 price_per_night 30 } }
    transports { car "Car" { seats 4 price 40 } }
}
'''


def proposals(source):
    model = fellowship_language.metamodel().model_from_str(
        f'trip "Test" {{ {source} }}'
    )
    return list(find_proposals(model))


class GroupMatchingTests(unittest.TestCase):
    def test_people_without_wishes_still_get_proposals(self):
        found = proposals(
            CAR_AND_STAY
            + "person ana { free 01-07-2026 .. 03-07-2026 } "
            + "person marko { free 01-07-2026 .. 03-07-2026 }"
        )
        self.assertEqual(len(found), 3)
        self.assertEqual({item.people for item in found}, {("ana", "marko")})

    def test_separate_free_blocks_do_not_form_one_trip(self):
        found = proposals(
            CAR_AND_STAY
            + "person ana { free 01-07-2026 .. 02-07-2026 "
            + "free 03-07-2026 .. 04-07-2026 } "
            + "person marko { free 01-07-2026 .. 04-07-2026 }"
        )
        self.assertEqual(
            {(item.departure, item.return_date) for item in found},
            {
                (date(2026, 7, 1), date(2026, 7, 2)),
                (date(2026, 7, 3), date(2026, 7, 4)),
            },
        )

    def test_overlapping_free_blocks_do_not_duplicate_proposals(self):
        found = proposals(
            CAR_AND_STAY
            + "person ana { free 01-07-2026 .. 03-07-2026 "
            + "free 02-07-2026 .. 04-07-2026 } "
            + "person marko { free 01-07-2026 .. 04-07-2026 }"
        )
        self.assertEqual(len(found), len(set(found)))

    def test_except_keep_and_wish_dates_limit_the_trip(self):
        found = proposals(
            CAR_AND_STAY
            + "person ana { free 01-07-2026 .. 07-07-2026 { "
            + "except 02-07-2026 .. 06-07-2026 { "
            + "keep 03-07-2026 .. 04-07-2026 } } "
            + "wants budva { dates 03-07-2026 .. 04-07-2026 "
            + "seasons summer days 1 } } "
            + "person marko { free 01-07-2026 .. 07-07-2026 }"
        )
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].departure, date(2026, 7, 3))
        self.assertEqual(found[0].return_date, date(2026, 7, 4))

    def test_wishes_refusals_and_variants_act_together(self):
        found = proposals(
            CAR_AND_STAY
            + "person ana { partner marko free 01-07-2026 .. 04-07-2026 "
            + "wants budva { with partner only_if petar and (marko or jovan) "
            + "without mila days 2 people 3..4 transport car quality medium "
            + "dates 01-07-2026 .. 04-07-2026 seasons summer } } "
            + "person marko { free 01-07-2026 .. 04-07-2026 "
            + "refuses { budva { if_going jovan } } } "
            + "person petar { free 01-07-2026 .. 04-07-2026 } "
            + "person jovan { free 01-07-2026 .. 04-07-2026 } "
            + "person mila { free 01-07-2026 .. 04-07-2026 }"
        )
        ana = [item for item in found if "ana" in item.people]
        self.assertEqual(len(ana), 2)
        self.assertEqual({item.people for item in ana}, {("ana", "marko", "petar")})
        self.assertEqual({item.nights for item in ana}, {2})
        self.assertEqual({item.transport for item in ana}, {"car"})
        self.assertEqual({item.quality for item in ana}, {"medium"})

    def test_visa_and_conditional_refusal(self):
        source = '''
        place budva {
            requires_visa schengen
            stays { stay "Room" { quality low fits 2 price_per_night 20 } }
            transports {
                car "Car" { seats 2 price 30 }
                bus "Bus" { way oneway departs 01-07-2026 price_per_person 10 }
            }
        }
        person ana { visas [schengen] free 01-07-2026 .. 03-07-2026
            refuses { budva { seasons summer transport bus } } }
        person marko { visas [schengen] free 01-07-2026 .. 03-07-2026 }
        person petar { free 01-07-2026 .. 03-07-2026 }
        '''
        found = proposals(source)
        self.assertEqual({item.people for item in found}, {("ana", "marko")})
        self.assertEqual({item.transport for item in found}, {"car"})

    def test_one_person_requires_explicit_people_one(self):
        found = proposals(
            CAR_AND_STAY
            + "person ana { free 01-07-2026 .. 02-07-2026 "
            + "wants budva { people 1 } }"
        )
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].people, ("ana",))

    def test_cena_generator_prints_proposal(self):
        model = fellowship_language.metamodel().model_from_str(
            'trip "Test" { '
            + CAR_AND_STAY
            + "person ana { free 01-07-2026 .. 02-07-2026 } "
            + "person marko { free 01-07-2026 .. 02-07-2026 } }"
        )
        output = StringIO()
        with redirect_stdout(output):
            cena_generator.generator(None, model, None, False, False)
        self.assertIn(
            "budva: ana, marko 1-7-2026 .. 2-7-2026 "
            "nights=1 transport=car quality=medium",
            output.getvalue(),
        )


if __name__ == "__main__":
    unittest.main()
