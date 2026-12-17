import unittest

from semantic import Embedder, present, requires_duration_review, split_lines


class PresentationTests(unittest.TestCase):
    def test_preserve_supported_source_and_never_show_low_similarity(self):
        lines = ["Built a Tableau dashboard with sample sales.", "Still learning SQL."]
        results = present(lines, ["Data visualization", "SQL"], [(0, 0.51), (-1, -2)], 0.3)
        self.assertEqual(results[0]["evidence"], lines[0])
        self.assertEqual(results[1]["evidence"], "")
        self.assertEqual(results[1]["status"], "No clear evidence")

    def test_line_splitting_does_not_join_unrelated_claims(self):
        self.assertEqual(split_lines("  first\r\n\r\nsecond\n"), ["first", "second"])

    def test_screen_maps_candidate_to_original_line(self):
        class Fake:
            def rank(self, lines, query):
                assert lines == ["Built a PostgreSQL query.", "Presented findings."]
                assert query == ["SQL"]
                return [(0, 0.7)]

        lines = ["Watched a Docker demo.", "Built a PostgreSQL query.", "Presented findings."]
        self.assertEqual(Embedder.rank_screened(Fake(), lines, ["SQL"]), [(1, 0.7)])
        self.assertEqual(Embedder.rank_screened(Fake(), ["No Docker experience."], ["Docker"]), [(-1, -2.0)])

    def test_guard_common_duration_phrases_without_flagging_versions(self):
        positives = ["Python for 3+ years", "Three years of SQL", "a 6-month placement",
                     "2.5 yrs with R", "a year of C++", "３–５ years with Go"]
        negatives = ["Python 3", "Java 21", "ISO 27001", "monthly reporting"]
        for text in positives + negatives:
            with self.subTest(requirement=text):
                self.assertEqual(requires_duration_review(text), text in positives)

    def test_duration_warning_withholds_even_a_high_similarity(self):
        lines = ["Completed a one-week Python workshop.", "Created a Tableau dashboard."]
        duration, standard = present(
            lines, ["Three years of Python experience", "Data visualization"],
            [(0, 0.99), (1, 0.82)], 0.29,
        )
        self.assertEqual(duration["status"], "Manual review — verify duration separately")
        self.assertEqual(duration["evidence"], "")
        self.assertEqual(standard["evidence"], lines[1])

    def test_calendar_ranges_but_not_product_years_prompt_review(self):
        positive = ["Python since 2022", "React from 2021 through 2024", "Go between 2021 and 2024",
                    "SQL experience ２０２２–２０２５"]
        negative = ["SQL Server 2022", "Excel 2019", "Java 21 or 2024 LTS", "Python since 20220"]
        for text in positive + negative:
            with self.subTest(requirement=text):
                self.assertEqual(requires_duration_review(text), text in positive)


if __name__ == "__main__":
    unittest.main()
