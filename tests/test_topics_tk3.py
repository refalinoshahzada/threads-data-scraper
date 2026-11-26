"""Checks for TK3 stage 05: selection rule, coherence maths, output integrity."""
from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analysis"))
spec = importlib.util.spec_from_file_location("topics05", ROOT / "analysis/05_topics_v1.py")
tp = importlib.util.module_from_spec(spec)
sys.modules["topics05"] = tp
spec.loader.exec_module(tp)


def row(mts, nn, seed, n_topics, outlier, npmi, div=0.5):
    return {"min_topic_size": mts, "n_neighbors": nn, "seed": seed, "n_topics": n_topics, "outlier_share": outlier, "npmi": npmi, "diversity": div}


class ChooseTests(unittest.TestCase):
    def test_collapsed_seed_disqualifies_a_configuration(self):
        table = pd.DataFrame([row(15, 15, 1, 2, 0.0, 0.9), row(15, 15, 2, 40, 0.3, 0.9), row(15, 15, 3, 2, 0.0, 0.9),
                              row(40, 15, 1, 10, 0.2, 0.1), row(40, 15, 2, 11, 0.2, 0.1), row(40, 15, 3, 9, 0.2, 0.1)])
        self.assertEqual(tp.choose(table), (40, 15))

    def test_highest_npmi_among_eligible(self):
        table = pd.DataFrame([row(40, 10, s, 10, 0.2, 0.05) for s in (1, 2, 3)] + [row(80, 15, s, 8, 0.2, 0.09) for s in (1, 2, 3)])
        self.assertEqual(tp.choose(table), (80, 15))

    def test_no_eligible_configuration_stops(self):
        with self.assertRaises(ValueError):
            tp.choose(pd.DataFrame([row(15, 10, s, 44, 0.5, 0.0) for s in (1, 2, 3)]))


class CoherenceTests(unittest.TestCase):
    def test_always_together_scores_high_never_together_low(self):
        docs = np.array([[1, 1, 0, 0], [1, 1, 0, 0], [0, 0, 1, 1], [0, 0, 1, 1]], dtype=bool)
        vocab = {"a": 0, "b": 1, "c": 2, "d": 3}
        self.assertGreater(tp.npmi_coherence([["a", "b"]], docs, vocab), 0.9)
        self.assertEqual(tp.npmi_coherence([["a", "c"]], docs, vocab), -1.0)

    def test_diversity(self):
        self.assertEqual(tp.diversity([["a", "b"], ["a", "c"]]), 0.75)


class OutputTests(unittest.TestCase):
    path = ROOT / "data/analysis/05_topics_v1/topics.csv"

    @unittest.skipUnless(path.exists(), "topics not run")
    def test_every_unit_once_and_every_topic_named(self):
        out = pd.read_csv(self.path, dtype={"unit_id": str})
        final = pd.read_csv(ROOT / "data/processed/threads_2026-09_pp3_final.csv", dtype=str, keep_default_na=False)
        self.assertEqual(out.unit_id.tolist(), final.unit_id.tolist())
        names = json.loads((ROOT / "analysis/topic_names_v1.json").read_text(encoding="utf-8"))["names"]
        self.assertEqual(set(map(str, out.topic.unique())), set(names))


if __name__ == "__main__":
    unittest.main()
