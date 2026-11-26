"""Checks for TK3 stage 06: topic x sentiment table, association statistics, unit-table integrity."""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analysis"))
spec = importlib.util.spec_from_file_location("syn06", ROOT / "analysis/06_synthesis_v1.py")
syn = importlib.util.module_from_spec(spec)
sys.modules["syn06"] = syn
spec.loader.exec_module(syn)


class TopicSentimentTests(unittest.TestCase):
    def table(self):
        rows = [("a", "positif", "post", "annotated", False), ("a", "negatif", "reply", "predicted", False), ("a", "negatif", "reply", "predicted", False),
                ("b", "netral", "post", "predicted", False), ("b", "positif", "reply", "annotated", True), ("-1", "negatif", "reply", "predicted", False)]
        frame = pd.DataFrame(rows, columns=["topic", "label", "unit_type", "source", "positive_contested"])
        frame["topic_name"] = frame.topic.map({"a": "Topik A", "b": "Topik B", "-1": "Outlier"})
        frame["aspect"] = frame.topic.map({"a": "Aspek 1", "b": "Aspek 1", "-1": "Tanpa topik"})
        return frame.assign(thread_root_id=[str(i) for i in range(len(frame))])

    def test_counts_shares_aspects_and_total_row(self):
        out = syn.topic_sentiment(self.table(), ["Topik A", "Topik B", "Outlier"], ["Aspek 1", "Tanpa topik"])
        main = out[(out.subset == "all") & (out.level == "topic")].set_index("name")
        self.assertEqual(main.loc["Topik A", ["n_positif", "n_negatif", "n_netral"]].tolist(), [1, 2, 0])
        self.assertEqual(main.loc["Topik A", "pct_negatif"], 66.7)
        self.assertEqual(main.loc["Topik A", "aspect"], "Aspek 1")
        aspect = out[(out.subset == "all") & (out.level == "aspect")].set_index("name")
        self.assertEqual(int(aspect.loc["Aspek 1", "n"]), 5)
        self.assertEqual(int(out[(out.subset == "all") & (out.level == "all")].n.iloc[0]), 6)
        self.assertEqual(int(out[(out.subset == "annotated only") & (out.level == "all")].n.iloc[0]), 2)
        self.assertEqual(int(out[(out.subset == "without contested positives") & (out.level == "all")].n.iloc[0]), 5)


class StatTests(unittest.TestCase):
    def test_cramers_v_bounds(self):
        _, _, independent, _, _ = syn.cramers_v(np.array([[10, 20, 30], [20, 40, 60]]))
        _, _, perfect, _, _ = syn.cramers_v(np.array([[50, 0, 0], [0, 50, 0], [0, 0, 50]]))
        self.assertAlmostEqual(independent, 0.0, places=6)
        self.assertAlmostEqual(perfect, 1.0, places=6)

    def test_empty_rows_and_columns_are_dropped(self):
        _, _, v, dof, _ = syn.cramers_v(np.array([[5, 0, 1], [0, 0, 0], [1, 0, 5]]))
        self.assertEqual(dof, 1)
        self.assertGreater(v, 0)


class BootstrapTests(unittest.TestCase):
    def frame(self):
        rng = np.random.default_rng(0)
        topic = rng.choice(["a", "b", "c"], 300)
        label = np.where(rng.random(300) < 0.6, np.array(["positif", "negatif", "netral"])[pd.Series(topic).map({"a": 0, "b": 1, "c": 2}).to_numpy()],
                         rng.choice(list(syn.LABELS), 300))
        return pd.DataFrame({"topic_name": topic, "label": label, "thread_root_id": rng.integers(0, 60, 300).astype(str)})

    def test_bootstrap_is_seeded_and_brackets_point_estimate(self):
        frame = self.frame()
        a, b = syn.bootstrap_v(frame, 5), syn.bootstrap_v(frame, 5)
        self.assertEqual(a, b)
        v = syn.cramers_v(syn.sentiment_counts(frame, sorted(frame.topic_name.unique())))[2]
        self.assertLess(a[0], v + 0.1)
        self.assertGreater(a[1], v - 0.1)


class OutputTests(unittest.TestCase):
    path = ROOT / "data/analysis/06_synthesis_v1/unit_table.csv"

    @unittest.skipUnless(path.exists(), "synthesis not run")
    def test_unit_table_one_row_per_unit_with_sentiment_and_topic(self):
        table = pd.read_csv(self.path, dtype=str, keep_default_na=False)
        final = pd.read_csv(ROOT / "data/processed/threads_2026-09_pp3_final.csv", dtype=str, keep_default_na=False)
        self.assertEqual(table.unit_id.tolist(), final.unit_id.tolist())
        self.assertEqual(table.source.value_counts().to_dict(), {"predicted": 2560, "annotated": 853})
        self.assertTrue(set(table.label) <= set(syn.LABELS))
        self.assertTrue((table.topic_name != "").all())

    @unittest.skipUnless(path.exists(), "synthesis not run")
    def test_report_counts_add_up(self):
        out = pd.read_csv(ROOT / "reports/tk3_06_synthesis_v1_topic_sentiment.csv")
        totals = out[out.level == "all"].set_index("subset").n
        self.assertEqual((totals["all"], totals["annotated only"], totals["predicted only"]), (3413, 853, 2560))
        for (subset, level), frame in out.groupby(["subset", "level"]):
            self.assertEqual(int(frame.n.sum()), int(totals[subset]))


if __name__ == "__main__":
    unittest.main()
