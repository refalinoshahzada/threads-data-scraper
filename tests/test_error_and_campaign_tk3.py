"""Checks for TK3 stages 07 (error analysis) and 08 (campaign sensitivity)."""
from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analysis"))


def load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "analysis" / file)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


err = load("err07", "07_error_analysis_v1.py")
camp = load("camp08", "08_campaign_sensitivity_v1.py")


def scored(rows):
    frame = pd.DataFrame(rows, columns=["unit_id", "unit_type", "label", "p_positif", "p_negatif", "p_netral"])
    frame["text_model"] = "teks mbg anggaran contoh"
    return err.with_predictions(frame)


class ErrorTableTests(unittest.TestCase):
    def setUp(self):
        self.frame = scored([("1", "post", "positif", 0.1, 0.8, 0.1), ("2", "reply", "negatif", 0.1, 0.8, 0.1),
                             ("3", "reply", "netral", 0.1, 0.2, 0.7), ("4", "reply", "negatif", 0.1, 0.3, 0.6)])

    def test_predictions_and_error_flag(self):
        self.assertEqual(self.frame.pred.tolist(), ["negatif", "negatif", "netral", "netral"])
        self.assertEqual(self.frame.error.tolist(), [True, False, False, True])

    def test_class_type_table_counts_add_up(self):
        table = err.class_type_table(self.frame)
        total = table[(table.group == "all") & (table.true_label == "all")].iloc[0]
        self.assertEqual((total.n, total.errors), (4, 2))
        by_type = table[(table.group != "all") & (table.true_label == "all")]
        self.assertEqual(int(by_type.n.sum()), 4)

    def test_confusion_rows_sum_to_class_support(self):
        counts, pct = err.confusion(self.frame)
        self.assertEqual(counts.sum(), 4)
        self.assertTrue(np.allclose(pct[counts.sum(axis=1) > 0].sum(axis=1), 100))

    def test_confidence_bins_cover_every_unit(self):
        table = err.confidence_table(self.frame)
        self.assertEqual(int(table[~table.confidence.str.startswith("mean")].n.sum()), 4)


class CategoryTests(unittest.TestCase):
    def check(self, categories, errors):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cats.csv"
            pd.DataFrame(categories, columns=["unit_id", "category"]).to_csv(path, index=False)
            original, err.CATEGORY_FILE = err.CATEGORY_FILE, path
            try:
                return err.attach_categories(pd.DataFrame({"unit_id": errors, "label": "positif", "pred": "negatif", "confidence": 0.9}))
            finally:
                err.CATEGORY_FILE = original

    def test_exact_match_is_accepted(self):
        out = self.check([("1", "bantahan_pro"), ("2", "kritik_tersirat")], ["1", "2"])
        self.assertEqual(len(out), 2)

    def test_missing_unknown_or_extra_categories_stop(self):
        with self.assertRaises(ValueError):
            self.check([("1", "bantahan_pro")], ["1", "2"])
        with self.assertRaises(ValueError):
            self.check([("1", "bantahan_pro"), ("2", "bukan_kategori")], ["1", "2"])
        with self.assertRaises(ValueError):
            self.check([("1", "bantahan_pro"), ("2", "bantahan_pro"), ("3", "bantahan_pro")], ["1", "2"])


class CampaignTests(unittest.TestCase):
    def test_selection_ignores_only_the_campaign_flag(self):
        base = {"in_all": True, "flag_campaign": True, "flag_not_relevant": False, "flag_bot": False}
        full = pd.DataFrame([{**base, "unit_id": "keep"}, {**base, "unit_id": "no_all", "in_all": False},
                             {**base, "unit_id": "plain", "flag_campaign": False}, {**base, "unit_id": "off", "flag_not_relevant": True},
                             {**base, "unit_id": "bot", "flag_bot": True}])
        self.assertEqual(camp.campaign_units(full).unit_id.tolist(), ["keep"])

    def test_share_rows_sum_to_one(self):
        rows = camp.share_rows("g", pd.Series(["negatif"] * 6 + ["netral"] * 3 + ["positif"]))
        self.assertAlmostEqual(sum(r["share"] for r in rows), 1.0, places=3)
        self.assertEqual(sum(r["n"] for r in rows), 10)


class OutputTests(unittest.TestCase):
    path = ROOT / "reports/tk3_08_campaign_sensitivity_v1_distribution.csv"

    @unittest.skipUnless(path.exists(), "stage 08 not run")
    def test_campaign_and_main_counts(self):
        dist = pd.read_csv(self.path)
        total = {g: int(d.n.sum()) for g, d in dist.groupby("group")}
        self.assertEqual(total["main_corpus"], 3413)
        self.assertEqual(total["main_plus_campaign"], 3413 + total["campaign_units"])

    @unittest.skipUnless((ROOT / "data/analysis/07_error_analysis_v1/validation_errors.csv").exists(), "stage 07 not run")
    def test_validation_errors_all_categorised(self):
        errors = pd.read_csv(ROOT / "data/analysis/07_error_analysis_v1/validation_errors.csv")
        self.assertEqual(len(errors), 15)
        self.assertTrue(errors.category.isin(err.CATEGORIES).all())


if __name__ == "__main__":
    unittest.main()
