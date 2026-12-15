"""Focused stdlib tests; no Scrapy or live requests required."""
import unittest
from acquisition.bug_hr import clean


class BugHrTitleSanitizerTests(unittest.TestCase):
    def test_reviewed_hardware_titles(self):
        # Minimal hardware-only regressions from the three independently reviewed
        # source cases; original receipts remain private and immutable.
        for title in (
            "[Prodaja] 16GB (2x8GB) DDR4-3600 CL14-14-14-34 1.4",
            "[Prodaja] Gaming PC Ryzen7 7700 3080..",
            "[Prodaja] Dell XPS 13 7390 512GB NVME RAM16GB i7 1",
        ):
            with self.subTest(title=title):
                self.assertEqual(clean(title), title)

    def test_other_hardware_numbers(self):
        for title in (
            "Ryzen 7 9800X3D RTX 5090 32GB 6000 CL30-38-38-96",
            "Intel 12400 3060 12GB 512GB",
            "DDR4 3200 16-18-18-36 1.35V",
            "Dell 13 7390 512 16GB",
            "RTX 4090 7900 5800 32GB",
            "Ryzen 9600 3080", "Ryzen 9800 4090", "GTX 970 980 960",
            "Ryzen 9900 9070", "Ryzen 9700 7800", "Radeon 9000 1200",
            "NVMe 1TB 7000/5000 MB/s",
            "RAM 2 x 16 GB 6000 MT/s",
        ):
            with self.subTest(title=title):
                self.assertEqual(clean(title), title)

    def test_contact_redaction(self):
        # Synthetic strings only; example.invalid is a reserved domain.
        for contact in (
            "0910000000", "091 000 0000", "091-000-0000", "(091) 000 0000",
            "091/000-0000", "01 000 0000", "+385 91 000 0000",
            "00385 91 000 0000", "385 91 000 0000", "91 000 0000",
            "+44 7700 900123", "tel: 123 000 000", "mob. (091) 000 0000",
            "kontakt: 123-000-000", "WhatsApp: +385 91 000 0000",
            "seller@example.invalid", "1234567890",
        ):
            with self.subTest(contact=contact):
                title = "RTX 3080 " + contact
                cleaned = clean(title)
                self.assertTrue(cleaned.startswith("RTX 3080 "), cleaned)
                self.assertIn("[redacted]", cleaned)
                self.assertNotRegex(cleaned[len("RTX 3080 "):], r"\d|@")
                self.assertEqual(clean(cleaned), cleaned)

    def test_mixed_title_and_contacts(self):
        title = "Ryzen7 7700 3080 / kontakt: 091 000 0000 / seller@example.invalid"
        self.assertEqual(clean(title), "Ryzen7 7700 3080 / kontakt: [redacted] / [redacted]")
        self.assertEqual(clean("  RTX\t3080\n 12GB  "), "RTX 3080 12GB")


if __name__ == "__main__":
    unittest.main()
