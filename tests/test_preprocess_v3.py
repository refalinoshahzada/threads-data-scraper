"""Checks for preprocess_v3 rules (synthetic frames) and, when private data exists, its outputs."""
from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


pp3 = load("preprocess_v3", "preprocessing/preprocess_v3.py")
verifier = load("verify_manifest", "scripts/verify_manifest.py")


class ModelTextTests(unittest.TestCase):
    def test_masks_url_and_mention_lowercases_and_describes_emoji(self):
        out = pp3.model_text("Cek https://x.co/a @someone MBG 2027 \U0001F62D")
        self.assertIn("HTTPURL", out)
        self.assertIn("@USER", out)
        self.assertNotIn("https", out)
        self.assertIn("mbg 2027", out)
        self.assertIn("loudly_crying_face", out)

    def test_negation_and_word_order_are_kept(self):
        self.assertEqual(pp3.model_text("Tidak setuju anggaran ini"), "tidak setuju anggaran ini")


class RelevanceRuleTests(unittest.TestCase):
    def frame(self):
        rows = [  # unit_id, type, root, text, mentions_mbg, offtopic, in_clean
            ("1", "post", "1", "anggaran MBG 2027 terlalu besar", True, False, True),
            ("2", "reply", "1", "anggaran segini besar sekali", False, False, True),      # rejected prototype rule
            ("3", "reply", "1", "setuju mbg tetap jalan", True, False, False),              # relevant but flagged
            ("4", "reply", "9", "MBG 2027 mantap", True, False, True),                       # root is off-topic
            ("5", "reply", "1", "wkwk", False, False, True),                                 # context only, no cue
            ("9", "post", "9", "MBG 2027 vespa", True, True, True),                          # off-topic root post
        ]
        return pd.DataFrame(rows, columns=["unit_id", "unit_type", "thread_root_id", "text_clean",
                                           "mentions_mbg", "flag_offtopic", "in_clean"])

    def test_only_own_mention_inside_in_clean_reaches_final(self):
        out = pp3.step4b_relevance(self.frame()).set_index("unit_id")
        self.assertEqual(out.loc["1", "relevance_basis"], "own_mention")
        self.assertTrue(out.loc["1", "in_final"])
        self.assertFalse(out.loc["2", "in_final"])                     # reply relevant only through thread
        self.assertFalse(out.loc["3", "in_final"])                     # flagged units never reach final
        self.assertFalse(out.loc["4", "in_final"])                     # off-topic root
        self.assertFalse(out.loc["5", "in_final"])
        self.assertFalse(out.loc["9", "in_final"])

    def test_rejected_prototype_rule_is_only_an_audit_marker(self):
        out = pp3.step4b_relevance(self.frame()).set_index("unit_id")
        self.assertTrue(out.loc["2", "audit_root_and_cue_rejected"])
        self.assertFalse(out.loc["5", "audit_root_and_cue_rejected"])
        self.assertFalse(out.audit_root_and_cue_rejected.loc[out.in_final].any())


class ShortTextTests(unittest.TestCase):
    def test_flag_short_text_counts_words_not_tokens(self):
        df = pd.DataFrame({"text_clean": ["ya", "anggaran mbg terlalu besar sekali bagi negara", "HTTPURL @USER"],
                           "context_text": ["", "", ""]})
        out = pp3.step5_model_text(df)
        self.assertEqual(out.flag_short_text.tolist(), [True, False, True])


class PrivateOutputTests(unittest.TestCase):
    final = ROOT / "data/processed/threads_2026-09_pp3_final.csv"
    interim = ROOT / "data/interim/threads_2026-09_pp3_flagged.csv"

    def setUp(self):
        if not (self.final.exists() and self.interim.exists()):
            self.skipTest("private pp3 outputs unavailable")

    def test_final_is_exactly_in_final_rows_and_has_no_flagged_units(self):
        final = pd.read_csv(self.final, dtype=str, keep_default_na=False)
        full = pd.read_csv(self.interim, dtype=str, keep_default_na=False)
        flag = lambda c: full[c].str.lower().isin(["true", "1"])
        expected = full.loc[flag("in_final"), "unit_id"].tolist()
        self.assertEqual(final.unit_id.tolist(), expected)
        self.assertTrue(final.unit_id.is_unique)
        flagged = full.loc[flag("flag_bot") | flag("flag_campaign") | flag("flag_repeat_author"), "unit_id"]
        self.assertFalse(set(final.unit_id) & set(flagged))
        self.assertTrue(full.loc[full.unit_id.isin(final.unit_id), "relevance_basis"].eq("own_mention").all())

    def test_all_rows_and_raw_text_are_preserved_in_interim(self):
        full = pd.read_csv(self.interim, dtype=str, keep_default_na=False)
        raw = pd.read_csv(ROOT / "data/raw/threads_units_2026-09_v1.csv", dtype=str, keep_default_na=False)
        self.assertEqual(full.unit_id.tolist(), raw.unit_id.tolist())
        self.assertTrue((full.text_raw == raw.text).all())

    def test_funnel_end_matches_manifest_counts(self):
        funnel = pd.read_csv(ROOT / "reports/funnel_pp3.csv")
        manifest = json.loads((ROOT / "metadata/preprocessing_manifest_pp3.json").read_text(encoding="utf-8"))
        self.assertEqual(int(funnel.iloc[-1].n_out), manifest["counts"]["in_final"])
        self.assertEqual(int(funnel.iloc[0].n_in), manifest["counts"]["units"])

    def test_manifest_verifies(self):
        self.assertEqual(verifier.check(ROOT / "metadata/preprocessing_manifest_pp3.json"), [])


if __name__ == "__main__":
    unittest.main()
