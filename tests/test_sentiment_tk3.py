"""Checks for TK3 stage 04: model selection never sees test, probability order, metrics, output integrity."""
from __future__ import annotations

import importlib.util
import inspect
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


def toy(n_each=12):
    rows = []
    words = {"positif": "dukung bagus lanjut", "negatif": "tolak korupsi gagal", "netral": "info jadwal anggaran"}
    for label, text in words.items():
        for i in range(n_each):
            rows.append({"label": label, "text_model": f"{text} kata{i % 3} mbg"})
    return pd.DataFrame(rows)


class SelectionTests(unittest.TestCase):
    def test_selection_takes_only_train_and_validation(self):
        self.assertEqual(list(inspect.signature(sent.select_config).parameters), ["train", "validation"])

    def test_selection_is_deterministic(self):
        train, val = toy(), toy(4)
        a, grid_a = sent.select_config(train, val)
        b, grid_b = sent.select_config(train, val)
        self.assertEqual(a, b)
        pd.testing.assert_frame_equal(grid_a, grid_b)

    def test_probabilities_follow_label_order_and_sum_to_one(self):
        train = toy()
        model = sent.fit_model(train, "word", 1.0)
        proba = sent.predict_proba(model, pd.Series(["dukung bagus lanjut mbg", "tolak korupsi gagal mbg"]))
        self.assertTrue(np.allclose(proba.sum(axis=1), 1))
        self.assertEqual(list(sent.to_labels(proba)), ["positif", "negatif"])


class MetricTests(unittest.TestCase):
    def test_macro_f1_perfect_and_confusion(self):
        y = np.array(["positif", "negatif", "netral", "negatif"])
        self.assertEqual(sent.macro_f1(y, y), 1.0)
        rows = sent.confusion_rows("m", "test", y, y)
        self.assertEqual([r["pred_negatif"] for r in rows], [0, 2, 0])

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


class OutputTests(unittest.TestCase):
    path = ROOT / "data/analysis/04_sentiment_v1/baseline_predictions.csv"

    @unittest.skipUnless(path.exists(), "baseline not run")
    def test_predictions_cover_corpus_once(self):
        out = pd.read_csv(self.path, dtype=str, keep_default_na=False)
        final = pd.read_csv(ROOT / "data/processed/threads_2026-09_pp3_final.csv", dtype=str, keep_default_na=False)
        self.assertEqual(out.unit_id.tolist(), final.unit_id.tolist())
        self.assertEqual(out.unit_id.is_unique, True)
        self.assertEqual(out.source.value_counts().to_dict(), {"predicted": len(out) - 853, "annotated": 853})
        self.assertTrue((out.loc[out.source == "annotated", "label_annotated"] != "").all())
        self.assertTrue((out.loc[out.source == "predicted", "label_annotated"] == "").all())


if __name__ == "__main__":
    unittest.main()
