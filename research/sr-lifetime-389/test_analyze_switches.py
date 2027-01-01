import unittest
from analyze_switches import parse, summary


class SwitchTests(unittest.TestCase):
    def test_pair_not_infer_peak_from_last_budget(self):
        raw = """[launcher] Play • private/path
[stderr] 2026-12-29T18:31:45.100000Z INFO vodka: vodka build version="0.10.0" build="VODKA-BUILD-ID:abc;"
[stderr] 2026-12-29T18:31:45.200000Z INFO larp_gpu::dlss: the title made its FidelityFX context upscaler="XeSS" max_render=832x464 max_upscale=1664x936
[stderr] 2026-12-29T18:31:45.600000Z INFO larp_gpu::dlss: the title made its FidelityFX context upscaler="XeSS" max_render=960x544 max_upscale=1664x936
[stderr] 2026-12-29T18:31:46.000000Z INFO alias pool: isolated layout cannot confirm streaming headroom memory=Some(Figures { budget: 5276762112, system: 5276762112, used: 8387117056 })
[stderr] 2026-12-29T18:32:25.000000Z INFO card memory summary pools=AliasPool 2535, Geometry 1078 card_mb=7444 budget_mb=5032 min_headroom_mb=-5133
[launcher] Play finished
[launcher] Play • private/path2
[stderr] 2026-12-29T18:38:47.000000Z INFO card memory summary pools=AliasPool 1269 card_mb=5000 budget_mb=5002
[launcher] Game stopped"""
        one, two = map(summary, parse(raw))
        self.assertEqual(one["largest_isolated_refusal"]["used_bytes"], 8387117056)
        self.assertEqual(one["worst_paired_headroom"]["min_headroom_mb"], -5133)
        self.assertEqual(one["largest_observed_summary"]["alias_pool_mb"], 2535)
        self.assertEqual(len(one["switches"][0]["refusals_within_2s"]), 1)
        self.assertEqual(two["over_budget_summaries"], 0)
        self.assertIsNone(two["worst_paired_headroom"])
        self.assertNotIn("private", str(one))

    def test_empty_and_no_cross_session(self):
        self.assertEqual(parse("no Play"), [])
        row = summary(parse("[launcher] Play • C:/x\n[launcher] Game stopped")[0])
        self.assertEqual(row["context_count"], 0)
        self.assertIsNone(row["largest_isolated_refusal"])


if __name__ == "__main__":
    unittest.main()
