import unittest

from codex_statusline.cli import format_compact, human_int, pct, short_text


class FormattingTest(unittest.TestCase):
    def test_human_int(self) -> None:
        self.assertEqual(human_int(None), "-")
        self.assertEqual(human_int(999), "999")
        self.assertEqual(human_int(12_300), "12k")
        self.assertEqual(human_int(1_250_000), "1.2M")

    def test_pct(self) -> None:
        self.assertEqual(pct(None, 10), "-")
        self.assertEqual(pct(0, 10), "-")
        self.assertEqual(pct(25, 100), "25%")

    def test_short_text(self) -> None:
        self.assertEqual(short_text("hello world", 20), "hello world")
        self.assertEqual(short_text("hello world", 8), "hello w...")

    def test_format_compact(self) -> None:
        status = {
            "title_short": "Build statusline",
            "model": "gpt-5.5",
            "reasoning_effort": "high",
            "total": {
                "total_tokens": 123_456,
                "input_tokens": 100_000,
                "cached_input_tokens": 80_000,
                "output_tokens": 20_000,
                "reasoning_output_tokens": 3_456,
            },
            "last": {"total_tokens": 10_000},
            "cache_hit_percent": "80%",
            "context_used_percent": "42%",
            "rate_limits": {},
        }

        self.assertEqual(
            format_compact(status),
            "Build statusline | gpt-5.5 high | tok 123k | in 100k | "
            "cache 80k/80% | out 20k | rsn 3k | ctx 42% | last 10k",
        )


if __name__ == "__main__":
    unittest.main()
