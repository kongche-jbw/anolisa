"""Check the local latency report without imposing a timing threshold."""

import os
from pathlib import Path
import tempfile
import unittest

from tool_latency import MODES, measure, summarize


class ToolLatencyTests(unittest.IsolatedAsyncioTestCase):
    def test_paired_deltas_precede_nearest_rank_percentiles(self) -> None:
        rows = [
            {"direct": 1, "wrapper": 8, "profile": 4},
            {"direct": 5, "wrapper": 6, "profile": 9},
            {"direct": 3, "wrapper": 5, "profile": 5},
        ]
        summary = summarize(rows)
        self.assertEqual(summary["wrapper"]["latency_ns"], {"p50": 6, "p95": 8})
        self.assertEqual(summary["wrapper"]["added_ns"], {"p50": 2, "p95": 7})

    @unittest.skipUnless("AW_TEST_BINARY" in os.environ, "requires AW_TEST_BINARY")
    async def test_counts_include_warmup_but_timings_exclude_it(self) -> None:
        for observe_only in (True, False):
            with self.subTest(observe_only=observe_only), tempfile.TemporaryDirectory(dir="/tmp") as tmp:
                report = await measure(Path(tmp), samples=1, warmup=1, observe_only=observe_only)
                self.assertEqual(report["verified_calls_per_mode"], 2)
                self.assertEqual(report["verified_denials"], 0 if observe_only else 2)
                self.assertEqual(report["verified_provider_calls"], 0 if observe_only else 16)
                self.assertEqual(len(report["rounds_ns"]), 1)
                self.assertEqual(set(report["rounds_ns"][0]), set(MODES))
