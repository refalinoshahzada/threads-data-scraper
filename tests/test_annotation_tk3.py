"""Checks for TK3 stage 03: consensus rule, vote validation, quality maths, audit, 25% selection, leakage-safe split."""
from __future__ import annotations

import csv
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analysis"))
spec = importlib.util.spec_from_file_location("anno03", ROOT / "analysis/03_annotation_v1.py")
anno = importlib.util.module_from_spec(spec)
sys.modules["anno03"] = anno
spec.loader.exec_module(anno)


def vote(decision, aside="", cue="eksplisit"):
    return {"decision": decision, "set_aside_reason": aside, "evidence_cue": "" if decision == "sisihkan" else cue}


class ConsensusTests(unittest.TestCase):
    def test_two_of_three_label_wins(self):
        self.assertEqual(anno.decide([vote("positif"), vote("positif"), vote("netral")]), ("labeled", "positif", 2, ""))

    def test_unanimous(self):
        self.assertEqual(anno.decide([vote("negatif")] * 3)[:3], ("labeled", "negatif", 3))

    def test_majority_set_aside_is_not_a_label(self):
        status, label, count, reason = anno.decide(
            [vote("sisihkan", "konteks_kurang"), vote("sisihkan", "di_luar_sasaran"), vote("negatif")])
        self.assertEqual((status, label, count), ("set_aside", "", 2))
        self.assertIn(reason, anno.ASIDE)

    def test_three_way_split_is_set_aside_without_forced_label(self):
        self.assertEqual(anno.decide([vote("positif"), vote("negatif"), vote("netral")]),
                         ("set_aside", "", 1, "tanpa_mayoritas"))

    def test_every_possible_vote_triple_gives_a_label_or_a_set_aside(self):
        import itertools
        for triple in itertools.product(anno.DECISIONS, repeat=3):
            aside = "konteks_kurang"
            status, label, _, _ = anno.decide([vote(d, aside if d == "sisihkan" else "") for d in triple])
            self.assertIn(status, ("labeled", "set_aside"))
            self.assertEqual(bool(label), status == "labeled")
            self.assertNotEqual(label, "sisihkan")


class VoteValidationTests(unittest.TestCase):
    def row(self, **kw):
        base = {"unit_id": "1", "agent_id": "literal", "guide_version": "tk3_v2", "sample_version": "b2",
                "decision": "negatif", "set_aside_reason": "", "evidence_cue": "eksplisit", "reason": "mengkritik besar"}
        return {**base, **kw}

    def check(self, row, agent="literal", version="b2"):
        anno.validate_votes([row], agent, version, "t")

    def test_valid_rows_pass(self):
        self.check(self.row())
        self.check(self.row(decision="sisihkan", set_aside_reason="konteks_kurang", evidence_cue=""))

    def test_rejects_invalid_values(self):
        for bad in (self.row(decision="abstain"), self.row(evidence_cue="low"), self.row(set_aside_reason="konteks_kurang"),
                    self.row(decision="sisihkan", evidence_cue=""), self.row(reason="x"), self.row(guide_version="tk3_v1"),
                    self.row(agent_id="skeptical")):
            with self.assertRaises(ValueError):
                self.check(bad)

    def test_rejects_wrong_columns(self):
        with self.assertRaises(ValueError):
            self.check({"unit_id": "1", "decision": "negatif"})

    def test_unit_order_must_match_across_personas(self):
        rows = lambda ids: [self.row(unit_id=i) for i in ids]
        per = {a: rows(["1", "2"]) for a in anno.AGENTS}
        order, _ = anno.votes_by_unit(per)
        self.assertEqual(order, ["1", "2"])
        per["skeptical"] = rows(["2", "1"])
        with self.assertRaises(ValueError):
            anno.votes_by_unit(per)

    def test_read_agent_votes_rejects_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "v.csv")
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=anno.VOTE_FIELDS)
                writer.writeheader()
                writer.writerows([self.row(), self.row()])
            with self.assertRaises(ValueError):
                anno.read_agent_votes([path], "literal", "b2")


class KappaTests(unittest.TestCase):
    def test_fleiss_perfect_and_cohen_chance(self):
        self.assertAlmostEqual(anno.fleiss_kappa([["positif"] * 3, ["negatif"] * 3, ["netral"] * 3, ["sisihkan"] * 3]), 1.0)
        labels = ["a", "b"] * 20
        self.assertAlmostEqual(anno.cohen_kappa(labels, labels), 1.0)
        self.assertLess(anno.cohen_kappa(labels, labels[1:] + labels[:1]), 0)


class SplitTests(unittest.TestCase):
    def frame(self, n=120):
        rows = [(f"u{i}", f"t{i // 2}", f"a{i}", f"d{i}",
                 "positif" if i % 10 == 0 else ("netral" if i % 3 == 0 else "negatif")) for i in range(n)]
        return pd.DataFrame(rows, columns=["unit_id", "thread_root_id", "author_hash", "dup_key", "label"])

    def ratios(self):
        return dict(anno.SPLIT_RATIOS)

    def test_components_link_transitively(self):
        frame = pd.DataFrame([("1", "r1", "a1", "d1"), ("2", "r1", "a2", "d2"), ("3", "r3", "a2", "d3"),
                              ("4", "r4", "a4", "d3"), ("5", "r5", "a5", "d5")],
                             columns=["unit_id", "thread_root_id", "author_hash", "dup_key"])
        comp = anno.components(frame)
        self.assertEqual(len({comp[u] for u in "1234"}), 1)
        self.assertNotEqual(comp["5"], comp["1"])

    def test_no_component_crosses_partitions_and_positives_reach_every_partition(self):
        part, comp = anno.assign_stratified(self.frame(), self.ratios(), 3)
        seen = {}
        for unit, p in part.items():
            seen.setdefault(comp[unit], set()).add(p)
        self.assertTrue(all(len(v) == 1 for v in seen.values()))
        frame = self.frame().assign(part=lambda d: d.unit_id.map(part))
        self.assertTrue((frame[frame.label == "positif"].groupby("part").size() >= 1).all())
        self.assertEqual(len(part), 120)

    def test_select_labeled_keeps_every_positive_hits_target_and_keeps_ratio(self):
        rows = ([(f"p{i}", "b", "positif") for i in range(10)] + [(f"n{i}", "b", "negatif") for i in range(60)]
                + [(f"m{i}", "b", "netral") for i in range(30)])
        labeled = pd.DataFrame(rows, columns=["unit_id", "batch", "label"])
        out = anno.select_labeled(labeled, 50, 7)
        kept = out[out.selected]
        self.assertEqual(len(kept), 50)
        self.assertEqual(int((kept.label == "positif").sum()), 10)
        self.assertEqual(int((kept.label == "negatif").sum()), 27)
        self.assertEqual(int((kept.label == "netral").sum()), 13)
        self.assertTrue(out.equals(anno.select_labeled(labeled, 50, 7)))

    def test_select_labeled_rejects_impossible_targets(self):
        labeled = pd.DataFrame([("a", "b", "positif"), ("b", "b", "positif"), ("c", "b", "negatif")],
                               columns=["unit_id", "batch", "label"])
        with self.assertRaises(ValueError):
            anno.select_labeled(labeled, 1, 1)
        with self.assertRaises(ValueError):
            anno.select_labeled(labeled, 9, 1)

    def test_split_is_deterministic(self):
        a, _ = anno.assign_stratified(self.frame(), self.ratios(), 3)
        b, _ = anno.assign_stratified(self.frame(), self.ratios(), 3)
        self.assertEqual(a, b)


class AuditTests(unittest.TestCase):
    cons = pd.DataFrame([("p1", "labeled", "positif", 3), ("p2", "labeled", "positif", 2), ("n1", "labeled", "negatif", 2),
                         ("n2", "labeled", "netral", 3)], columns=["unit_id", "status", "label", "agreeing_votes"])

    def vote(self, unit, decision):
        return {"unit_id": unit, "agent_id": "verifier", "guide_version": "tk3_v2", "sample_version": "audit",
                "decision": decision, "set_aside_reason": "konteks_kurang" if decision == "sisihkan" else "",
                "evidence_cue": "" if decision == "sisihkan" else "eksplisit", "reason": "alasan singkat"}

    def test_every_positive_is_checked_and_disagreement_is_flagged(self):
        audit = anno.audit_table(self.cons, [self.vote("p1", "positif"), self.vote("p2", "sisihkan"), self.vote("n1", "negatif")])
        self.assertEqual(audit.set_index("unit_id").kind.to_dict(), {"p1": "positive_check", "p2": "positive_check", "n1": "random_2of3_check"})
        self.assertEqual(audit[~audit.confirmed].unit_id.tolist(), ["p2"])

    def test_missing_positive_or_unanimous_random_unit_is_rejected(self):
        with self.assertRaises(ValueError):
            anno.audit_table(self.cons, [self.vote("p1", "positif")])
        with self.assertRaises(ValueError):
            anno.audit_table(self.cons, [self.vote("p1", "positif"), self.vote("p2", "positif"), self.vote("n2", "netral")])


class PrivateOutputTests(unittest.TestCase):
    def setUp(self):
        self.data = ROOT / "data/analysis/03_annotation_v1"
        if not (self.data / "split.csv").exists() or not (self.data / "sample/round2.csv").exists():
            self.skipTest("private annotation data unavailable")

    def test_round2_sample_is_disjoint_from_round1_follows_the_votes_and_hides_the_frame(self):
        import tk3_common as common
        sample = pd.read_csv(self.data / "sample/round2.csv", dtype=str)
        blind = pd.read_csv(self.data / "sample/round2_blind.csv", dtype=str)
        _, final = common.load_corpus()
        ids1, _, _ = anno.round_votes(anno.ROUNDS["batch1"], set(final.unit_id))
        ids2, _, _ = anno.round_votes(anno.ROUNDS["batch2"], set(final.unit_id))
        self.assertEqual(sample.unit_id.tolist(), ids2)
        self.assertFalse(set(ids1) & set(ids2))
        self.assertEqual(list(blind.columns), list(anno.BLIND_FIELDS))
        self.assertEqual(set(sample.frame), {"uniform_random", "support_cue"})

    def test_split_has_no_leakage_and_keeps_every_positive(self):
        import tk3_common as common
        split = pd.read_csv(self.data / "split.csv", dtype=str)
        cons = pd.read_csv(self.data / "consensus.csv", dtype=str, keep_default_na=False)
        self.assertTrue(set(split.unit_id) <= set(cons[cons.status == "labeled"].unit_id))
        full, final = common.load_corpus()
        self.assertTrue(set(cons.unit_id) <= set(final.unit_id))
        frame = full[full.unit_id.isin(split.unit_id)][["unit_id", "thread_root_id", "author_hash", "dup_key"]]
        comp = anno.components(frame)
        seen = {}
        for unit, part in zip(split.unit_id, split.partition):
            seen.setdefault(comp[unit], set()).add(part)
        self.assertTrue(all(len(v) == 1 for v in seen.values()))
        self.assertEqual(set(split.partition), {"train", "validation", "test"})
        self.assertEqual(len(split), round(anno.LABELED_SHARE * len(final)))
        positives = cons[(cons.status == "labeled") & (cons.label == "positif")].unit_id
        self.assertTrue(set(positives) <= set(split.unit_id))


if __name__ == "__main__":
    unittest.main()
