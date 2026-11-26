"""Checks for TK3 stage 04: label order, metrics, fine-tune configuration, output integrity."""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analysis"))
spec = importlib.util.spec_from_file_location("sent04", ROOT / "analysis/04_sentiment_v1.py")
sent = importlib.util.module_from_spec(spec)
sys.modules["sent04"] = sent
spec.loader.exec_module(sent)


class MetricTests(unittest.TestCase):
    def test_macro_f1_perfect_and_confusion(self):
        y = np.array(["positif", "negatif", "netral", "negatif"])
        self.assertEqual(sent.macro_f1(y, y), 1.0)
        rows = sent.confusion_rows("m", "test", y, y)
        self.assertEqual([r["pred_negatif"] for r in rows], [0, 2, 0])

    def test_labels_follow_probability_columns(self):
        proba = np.array([[0.7, 0.2, 0.1], [0.1, 0.8, 0.1], [0.2, 0.2, 0.6]])
        self.assertEqual(list(sent.to_labels(proba)), ["positif", "negatif", "netral"])

    def test_bootstrap_is_seeded(self):
        y = np.array(["positif", "negatif", "netral"] * 10)
        p = np.array(["positif", "negatif", "negatif"] * 10)
        self.assertEqual(sent.bootstrap_ci(y, p, 1), sent.bootstrap_ci(y, p, 1))


class FinetuneConfigTests(unittest.TestCase):
    def test_class_weights_favour_rare_class(self):
        w = sent.class_weights(pd.Series(["negatif"] * 8 + ["netral"] * 3 + ["positif"]))
        self.assertGreater(w[0], w[2])
        self.assertGreater(w[2], w[1])

    def test_three_seeds_and_pinned_length(self):
        self.assertEqual(len(set(sent.FINETUNE["seeds"])), 3)
        self.assertEqual(sent.FINETUNE["max_length"], 128)
        self.assertEqual(sent.model_spec()["revision"], "32e28c05b47e33b6675d2670a1745c50a65e987a")

    def test_weights_file_names_are_per_run(self):
        self.assertNotEqual(sent.weights_file(2e-5, 1), sent.weights_file(3e-5, 1))


class PredictOutputTests(unittest.TestCase):
    path = ROOT / "data/analysis/04_sentiment_v1/predictions.csv"

    @unittest.skipUnless(path.exists(), "predict not run")
    def test_annotated_keep_annotation_and_predicted_use_model(self):
        out = pd.read_csv(self.path, dtype=str, keep_default_na=False)
        ann, pre = out[out.source == "annotated"], out[out.source == "predicted"]
        self.assertEqual((len(ann), len(pre)), (853, 2560))
        self.assertTrue((ann.label == ann.label_annotated).all())
        self.assertTrue((pre.label == pre.label_model).all())
        self.assertTrue(set(out.label) <= set(sent.LABELS))
        probs = out[[f"p_{c}" for c in sent.LABELS]].astype(float)
        self.assertTrue(np.allclose(probs.sum(axis=1), 1, atol=1e-3))


if __name__ == "__main__":
    unittest.main()
