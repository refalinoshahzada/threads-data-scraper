from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
import xml.dom.minidom
from pathlib import Path
from unittest.mock import patch

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analysis"))


def load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


import tk3_charts as charts  # noqa: E402
import tk3_common as common  # noqa: E402

audit = load("audit01", "analysis/01_data_audit_v1.py")
desc = load("desc02", "analysis/02_descriptive_v1.py")
verifier = load("verify_manifest_t", "scripts/verify_manifest.py")


class TokenTests(unittest.TestCase):
    def test_tokens_drop_stopwords_masks_emoji_and_short_or_numeric_tokens(self):
        stop = {"yang", "dan"}
        tokens = desc.tokens_of("HTTPURL @USER yang anggaran dan 2027 mbg :loudly_crying_face: ok", stop)
        self.assertEqual(tokens, ["anggaran", "mbg"])

    def test_query_tokens_come_from_keywords_file(self):
        tokens = desc.query_tokens()
        self.assertTrue({"mbg", "anggaran", "2027", "triliun"} <= tokens)


class ChartTests(unittest.TestCase):
    def test_charts_are_well_formed_deterministic_and_escape_text(self):
        with tempfile.TemporaryDirectory() as folder:
            a, b = Path(folder, "a.svg"), Path(folder, "b.svg")
            for path in (a, b):
                charts.stacked_bar_svg(path, "A & B <test>", ["x<1", "y"], {"s1": [1, 2], "s2": [3, 0]}, ylabel="n")
            self.assertEqual(a.read_bytes(), b.read_bytes())
            xml.dom.minidom.parse(str(a))
            self.assertIn("A &amp; B &lt;test&gt;", a.read_text(encoding="utf-8"))
            charts.hbar_svg(Path(folder, "h.svg"), "t", ["a", "b"], [5, 2])
            xml.dom.minidom.parse(str(Path(folder, "h.svg")))


class AuditLogicTests(unittest.TestCase):
    def raw(self):
        return pd.DataFrame({
            "platform": ["threads", "threads", "other"], "unit_id": ["1", "2", "2"], "unit_type": ["post", "reply", "bogus"],
            "parent_id": [None, "1", None], "root_id": ["1", "1", "x"], "text": ["a", None, "c"],
            "created_at_utc": ["2026-09-04T01:00:00Z"] * 3, "created_at_wib": ["2026-09-04T08:00:00+07:00"] * 3,
            "like_count": ["0", "-1", "2"], "reply_count": ["0", "0", "0"], "repost_count": ["0", "0", "0"],
            "quote_count": ["0", "0", "0"], "permalink": ["https://x"] * 3, "author_hash": ["a" * 64] * 3,
            "matched_keywords": [None] * 3, "search_mode": ["recent", "reply_crawl", "weird"],
            "scraped_at_utc": ["2026-09-05T00:00:00Z"] * 3})

    def test_schema_table_counts_violations_per_column(self):
        window = (pd.Timestamp("2026-09-03T00:00:00+07:00"), pd.Timestamp("2026-09-30T23:59:59+07:00"))
        table = audit.schema_table(self.raw(), window).set_index("column")
        self.assertEqual(table.loc["platform", "violations"], 1)
        self.assertEqual(table.loc["unit_id", "violations"], 1)
        self.assertEqual(table.loc["unit_type", "violations"], 1)
        self.assertEqual(table.loc["like_count", "violations"], 1)
        self.assertEqual(table.loc["text", "violations"], 1)
        self.assertEqual(table.loc["search_mode", "violations"], 1)
        self.assertEqual(table.loc["parent_id", "missing_n"], 2)


class PrivateOutputTests(unittest.TestCase):
    def setUp(self):
        if not (common.INTERIM.exists() and common.FINAL.exists() and (ROOT / "reports/tk3_01_data_audit_v1_validity.csv").exists()):
            self.skipTest("private pp3 data or analysis outputs unavailable")
        self.reports = ROOT / "reports"

    def test_audit_hard_checks_pass_and_counts_match_funnel(self):
        validity = pd.read_csv(self.reports / "tk3_01_data_audit_v1_validity.csv").set_index("check")
        for check in ("unit_id_unique", "ids_digit_only", "created_at_wib_valid", "inside_window"):
            self.assertEqual(validity.loc[check, "n_violations"], 0, check)
        funnel = pd.read_csv(common.FUNNEL)
        summary = json.loads((self.reports / "tk3_01_data_audit_v1_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["raw_rows"], int(funnel.iloc[0].n_in))
        self.assertEqual(summary["final_rows"], int(funnel.iloc[-1].n_out))
        self.assertEqual(int(validity.loc["text_present", "n_violations"]), int(funnel.loc[funnel.step == "missing text", "n_flagged"].iloc[0]))

    def test_filter_impact_groups_are_consistent(self):
        impact = pd.read_csv(self.reports / "tk3_01_data_audit_v1_filter_impact.csv").set_index("group")
        removed = impact.loc[["removed_quality_or_duplicate", "removed_bot", "removed_campaign",
                              "removed_repetitive_author", "removed_not_relevant"], "n"].sum()
        self.assertEqual(int(removed + impact.loc["in_final", "n"]), int(impact.loc["all_units", "n"]))

    def test_descriptive_tables_add_up_to_the_corpus(self):
        final = pd.read_csv(common.FINAL, dtype=str)
        daily = pd.read_csv(self.reports / "tk3_02_descriptive_v1_daily.csv")
        self.assertEqual(int(daily.final.sum()), len(final))
        self.assertEqual(int(daily.raw_all.sum()), 9368)
        self.assertEqual(int(daily[["final_post", "final_reply", "final_self_thread"]].sum().sum()), len(final))
        self.assertEqual(int(pd.read_csv(self.reports / "tk3_02_descriptive_v1_hourly.csv").final.sum()), len(final))
        self.assertEqual(int(pd.read_csv(self.reports / "tk3_02_descriptive_v1_likes_bins.csv").units.sum()), len(final))
        threads = pd.read_csv(self.reports / "tk3_02_descriptive_v1_thread_structure.csv")
        self.assertEqual(int(threads.units.iloc[:5].sum()), len(final))

    def test_no_urls_or_author_hashes_in_reports(self):
        import re
        for path in self.reports.glob("tk3_0[12]_*"):
            if path.suffix in (".csv", ".json"):
                text = path.read_text(encoding="utf-8")
                self.assertIsNone(re.search(r"https?://", text), path.name)
                self.assertIsNone(re.search(r"[0-9a-f]{64}", text), path.name)
        header = pd.read_csv(self.reports / "tk3_02_descriptive_v1_terms.csv").columns.tolist()
        self.assertEqual(header, ["list", "rank", "term", "units", "pct"])

    def test_manifests_verify(self):
        for name in ("analysis_01_data_audit_v1_manifest.json", "analysis_02_descriptive_v1_manifest.json"):
            self.assertEqual(verifier.check(ROOT / "metadata" / name), [], name)


class ManifestSourceTests(unittest.TestCase):
    def test_historical_source_accepts_documentation_only_changes(self):
        original = b'def count():\n    """Count records."""\n    return 1\n'
        digest = verifier.sha256(original)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "count.py"
            with patch.object(verifier, "ROOT", root), patch.object(
                verifier.subprocess, "check_output", return_value=original,
            ):
                path.write_bytes(b"def count():\n    return 1\n")
                self.assertTrue(verifier.source_matches(path, digest))
                self.assertFalse(verifier.source_matches(path, "0" * 64))
                path.write_bytes(b"def count():\n    return 2\n")
                self.assertFalse(verifier.source_matches(path, digest))


class ChainTests(unittest.TestCase):
    def manifests(self, folder: Path, second_input: str) -> list[Path]:
        first = {"outputs": {"data/a.csv": "h1"}}
        second = {"inputs": {"data/a.csv": second_input}, "outputs": {"data/b.csv": "h2"}}
        paths = []
        for name, content in (("first.json", first), ("second.json", second)):
            (folder / name).write_text(json.dumps(content), encoding="utf-8")
            paths.append(folder / name)
        return paths

    def test_stale_input_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(verifier.chain_problems(self.manifests(Path(tmp), "h1")), [])
            self.assertEqual(len(verifier.chain_problems(self.manifests(Path(tmp), "old"))), 1)

    def test_recorded_manifests_form_an_unbroken_chain(self):
        paths = [p for p in (ROOT / "metadata").glob("*manifest*.json") if "collection" not in p.name]
        self.assertEqual(verifier.chain_problems(paths), [])


if __name__ == "__main__":
    unittest.main()
