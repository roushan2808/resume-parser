"""Regression tests using synthetic resume data."""
import unittest

from parser import extract_emails, extract_phone_numbers, extract_skills, extract_sections


class ParserTests(unittest.TestCase):
    def test_phone_number(self):
        self.assertEqual(extract_phone_numbers("Phone: +91 98765 43210"), ["+91 98765 43210"])

    def test_phone_missing(self):
        self.assertEqual(extract_phone_numbers("2022 - 2026"), [])

    def test_email_duplicates(self):
        self.assertEqual(extract_emails("demo+test@example.com demo+test@example.com"),
                         ["demo+test@example.com"])

    def test_skills_case_and_boundaries(self):
        self.assertEqual(extract_skills("Python PYTHON SQL JavaScript"), ["javascript", "python", "sql"])

    def test_sections(self):
        self.assertEqual(extract_sections("Work Experience:\nDeveloped projects for clients\nSkills\nPython"),
                         {"work experience": "Developed projects for clients", "skills": "Python"})


if __name__ == "__main__":
    unittest.main()
