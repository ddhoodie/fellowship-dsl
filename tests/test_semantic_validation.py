import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from textx import TextXSemanticError

from fellowship import fellowship_language


class ModelParsingMixin:
    def parse(self, contents):
        return fellowship_language.metamodel().model_from_str(
            f'trip "Test" {{ {contents} }}'
        )


class PartnerValidationTests(ModelParsingMixin, unittest.TestCase):
    def test_matching_and_one_sided_partners_load(self):
        for marko in ("partner ana", ""):
            with self.subTest(marko=marko):
                model = self.parse(
                    "person ana { partner marko wants budva { with partner } } "
                    f"person marko {{ {marko} }}"
                )
                self.assertEqual(model.persons[0].partner, "marko")

    def test_conflicting_partner_is_rejected(self):
        with self.assertRaisesRegex(TextXSemanticError, "drugog partnera"):
            self.parse(
                "person ana { partner marko } "
                "person marko { partner mila } "
                "person mila {}"
            )

    def test_with_partner_requires_partner_field(self):
        with self.assertRaisesRegex(TextXSemanticError, "with partner zahteva partner"):
            self.parse("person ana { wants budva { with partner } }")

    def test_unresolved_names_are_allowed(self):
        model = self.parse(
            "person ana { partner marko knows [petar] "
            "wants budva { with partner only_if jovan without mila } "
            "refuses { kotor { if_going petar } } }"
        )
        self.assertEqual(len(model.persons), 1)
        self.assertEqual(model.persons[0].partner, "marko")

    def test_imported_partner_conflict_is_rejected(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "people.fellas").write_text("person marko { partner mila }")
            (root / "trip.fellas").write_text(
                'trip "Test" { import "people.fellas" person ana { partner marko } }'
            )
            with self.assertRaisesRegex(TextXSemanticError, "drugog partnera"):
                fellowship_language.metamodel().model_from_file(root / "trip.fellas")


class ExistingValidationTests(ModelParsingMixin, unittest.TestCase):
    def test_duplicate_trip_fields_still_fail(self):
        for field in (
            'description "first" description "second"',
            "currency eur currency usd",
        ):
            with self.subTest(field=field):
                with self.assertRaises(TextXSemanticError):
                    self.parse(field)

    def test_except_must_fit_free_and_keep_must_fit_except(self):
        cases = (
            "free 01-07-2026 .. 05-07-2026 { except 06-07-2026 }",
            "free 01-07-2026 .. 05-07-2026 { "
            "except 02-07-2026 { keep 03-07-2026 } }",
        )
        for calendar in cases:
            with self.subTest(calendar=calendar):
                with self.assertRaises(TextXSemanticError):
                    self.parse(f"person ana {{ {calendar} }}")


class NonsenseConfigurationTests(ModelParsingMixin, unittest.TestCase):
    def test_example_trip_still_loads(self):
        model = fellowship_language.metamodel().model_from_file(
            Path("examples/leto.fellas")
        )
        self.assertEqual(model.name, "Leto 2026")
        self.assertTrue(model.places)
        self.assertTrue(model.persons)

    def test_duplicate_local_names_are_rejected(self):
        with self.assertRaisesRegex(TextXSemanticError, "place budva se ponavlja"):
            self.parse("place budva {} place budva {}")
        with self.assertRaisesRegex(TextXSemanticError, "person ana se ponavlja"):
            self.parse("person ana {} person ana {}")

    def test_self_references_are_rejected(self):
        cases = (
            ("knows [ana]", "knows ne sme da navede sebe"),
            ("partner ana", "partner ne sme biti ista osoba"),
            ("wants budva { without ana }", "without ne sme da navede sebe"),
            ("wants budva { only_if ana }", "only_if ne sme da navede sebe"),
            ("refuses { budva { if_going ana } }", "if_going ne sme da navede sebe"),
        )
        for body, message in cases:
            with self.subTest(body=body):
                with self.assertRaisesRegex(TextXSemanticError, message):
                    self.parse(f"person ana {{ {body} }}")

    def test_two_wants_for_the_same_place_are_rejected(self):
        with self.assertRaisesRegex(TextXSemanticError, "wants budva se ponavlja"):
            self.parse(
                "person ana { wants budva { days 5 } wants budva { days 7 } }"
            )

    def test_wants_and_unconditional_refuse_are_rejected(self):
        with self.assertRaisesRegex(TextXSemanticError, "wants i refuses za budva"):
            self.parse(
                "person ana { wants budva {} refuses { budva {} } }"
            )

    def test_conditional_refuse_can_sit_next_to_wants(self):
        model = self.parse(
            "person ana { wants budva {} refuses { budva { seasons winter } } }"
        )
        self.assertEqual(model.persons[0].wants[0].place, "budva")

    def test_only_if_and_without_cannot_share_a_person(self):
        with self.assertRaisesRegex(TextXSemanticError, "i u only_if i u without"):
            self.parse(
                "person ana { wants budva { only_if marko without marko } }"
            )

    def test_with_partner_cannot_exclude_the_partner(self):
        with self.assertRaisesRegex(TextXSemanticError, "with partner i without marko"):
            self.parse(
                "person ana { partner marko "
                "wants budva { with partner without marko } }"
            )

    def test_returns_before_departs_is_rejected(self):
        with self.assertRaisesRegex(TextXSemanticError, "returns je pre departs"):
            self.parse(
                'place budva { transports { flight "late" { '
                "way return departs 10-07-2026 returns 08-07-2026 "
                "price_per_person 80 } } }"
            )

    def test_empty_calendar_after_except_is_rejected(self):
        with self.assertRaisesRegex(TextXSemanticError, "free nema nijedan dan"):
            self.parse(
                "person ana { free 04-07-2026 .. 05-07-2026 { except weekends } }"
            )
        with self.assertRaisesRegex(TextXSemanticError, "dates nema nijedan dan"):
            self.parse(
                "person ana { wants budva { "
                "dates 04-07-2026 .. 05-07-2026 { except weekends } } }"
            )

    def test_empty_blocks_are_rejected(self):
        cases = (
            ("place budva { stays { } }", "stays ne sme biti prazan"),
            ("place budva { transports { } }", "transports ne sme biti prazan"),
            ("person ana { refuses { } }", "refuses ne sme biti prazan"),
        )
        for body, message in cases:
            with self.subTest(body=body):
                with self.assertRaisesRegex(TextXSemanticError, message):
                    self.parse(body)

    def test_duplicate_list_entries_are_rejected(self):
        cases = (
            ("person ana { knows [marko, marko] }", "knows ima duplikat"),
            ("person ana { visas [schengen, schengen] }", "visas ima duplikat"),
            (
                "person ana { wants budva { quality [high, high] } }",
                "quality ima duplikat",
            ),
            (
                "person ana { wants budva { transport [car, car] } }",
                "transport ima duplikat",
            ),
            (
                "person ana { wants budva { seasons [summer, summer] } }",
                "seasons ima duplikat",
            ),
        )
        for body, message in cases:
            with self.subTest(body=body):
                with self.assertRaisesRegex(TextXSemanticError, message):
                    self.parse(body)

    def test_incomplete_place_and_unresolved_names_still_load(self):
        model = self.parse(
            "place budva {} "
            "person ana { knows [marko] wants kotor { only_if jovan } }"
        )
        self.assertEqual(model.places[0].name, "budva")
        self.assertEqual(model.persons[0].knows, ["marko"])


if __name__ == "__main__":
    unittest.main()
