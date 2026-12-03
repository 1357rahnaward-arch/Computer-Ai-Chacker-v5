"""Formatting tests. Unknown -> Unavailable. No faked data."""
from __future__ import annotations

import unittest

from src.core.formatting import (
    UNAVAILABLE,
    format_bytes,
    format_gb,
    format_mhz,
    format_percent,
    or_unavailable,
)


class TestFormatting(unittest.TestCase):
    def test_unknown_is_unavailable(self) -> None:
        self.assertEqual(format_bytes(None), UNAVAILABLE)
        self.assertEqual(format_gb(None), UNAVAILABLE)
        self.assertEqual(format_percent(None), UNAVAILABLE)
        self.assertEqual(format_mhz(None), UNAVAILABLE)
        self.assertEqual(or_unavailable(None), UNAVAILABLE)
        self.assertEqual(or_unavailable("   "), UNAVAILABLE)

    def test_format_bytes(self) -> None:
        self.assertEqual(format_bytes(0), "0 B")
        self.assertTrue(format_bytes(1024).endswith("KB"))
        self.assertTrue(format_bytes(1024 ** 3).endswith("GB"))

    def test_format_percent(self) -> None:
        self.assertEqual(format_percent(50, 0), "50%")
        self.assertEqual(format_percent(float("nan")), UNAVAILABLE)


if __name__ == "__main__":
    unittest.main()
