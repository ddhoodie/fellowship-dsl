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


if __name__ == "__main__":
    unittest.main()
