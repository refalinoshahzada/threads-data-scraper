"""Reading audit of the pp3 relevance rule (own MBG mention, or reply with root MBG + own cue word).

Run: python scripts/audit_relevance_pp3.py prepare     # blind file for raters (shuffled, no stratum)
     (two raters each write data/interim/relevance_audit_pp3/rater_a.csv and rater_b.csv)
     python scripts/audit_relevance_pp3.py summarize   # precision per stratum -> reports/relevance_audit_pp3.csv

Strata (from preprocess_v3.py): own_mention, root_and_cue (both inside in_final) and context_only_excluded
(in_clean units dropped by the rule). Raters never see the stratum. For every unit a rater answers twice:
  own_text     - judging from the unit's own text only: does it discuss the MBG/BGN 2027 budget allocation
                 (amount, source, priority, efficiency, transparency, financing)?  yes / no / unclear
  with_context - judging with the shown parent/root context: same question.        yes / no / unclear
Rater files: unit_id,rater,own_text,with_context,reason  (reason = short Indonesian paraphrase, no quotes).
Aggregates only are written to reports/; the blind file and rater files are private (data/).
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "data/interim/threads_2026-09_pp3_relevance_audit_sample.csv"
AUDIT_DIR = ROOT / "data/interim/relevance_audit_pp3"
REPORT = ROOT / "reports/relevance_audit_pp3.csv"
MANIFEST = ROOT / "metadata/relevance_audit_pp3_manifest.json"
SHUFFLE_SEED = 7
RATERS = ("rater_a", "rater_b")
ANSWERS = ("yes", "no", "unclear")


def sha256_of(path: Path) -> str:
    """SHA-256 of a file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare() -> None:
    """Write the blind rating file."""
    sample = pd.read_csv(SAMPLE, dtype=str, keep_default_na=False)
    shuffled = sample.sample(frac=1, random_state=SHUFFLE_SEED).reset_index(drop=True)
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)
    shuffled[["unit_id", "unit_type", "text_clean", "context_text"]].to_csv(
        AUDIT_DIR / "blind.csv", index=False, encoding="utf-8", quoting=csv.QUOTE_ALL)
    shuffled[["unit_id", "stratum"]].to_csv(AUDIT_DIR / "key.csv", index=False, encoding="utf-8")
    print(f"blind file: {len(shuffled)} units; strata {shuffled.stratum.value_counts().to_dict()}")


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """Wilson 95% interval of a proportion."""
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return round(centre - half, 3), round(centre + half, 3)


def cohen_kappa(a: list[str], b: list[str]) -> float:
    """Cohen kappa between two raters."""
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b)) / n
    expected = sum((a.count(c) / n) * (b.count(c) / n) for c in set(a) | set(b))
    return (observed - expected) / (1 - expected) if expected < 1 else 1.0


def read_rater(name: str, ids: list[str]) -> pd.DataFrame:
    """Read and validate one rater's file."""
    df = pd.read_csv(AUDIT_DIR / f"{name}.csv", dtype=str, keep_default_na=False)
    if list(df.columns) != ["unit_id", "rater", "own_text", "with_context", "reason"]:
        raise ValueError(f"{name}: columns differ")
    if sorted(df.unit_id) != sorted(ids) or df.unit_id.duplicated().any():
        raise ValueError(f"{name}: coverage differs")
    if not df.own_text.isin(ANSWERS).all() or not df.with_context.isin(ANSWERS).all():
        raise ValueError(f"{name}: invalid answer")
    return df.set_index("unit_id")


def summarize() -> None:
    """Precision per stratum with intervals and kappa."""
    key = pd.read_csv(AUDIT_DIR / "key.csv", dtype=str).set_index("unit_id").stratum
    ids = list(key.index)
    raters = {r: read_rater(r, ids) for r in RATERS}
    rows = []
    for stratum in ("own_mention", "root_and_cue", "context_only_excluded"):
        members = [u for u in ids if key[u] == stratum]
        n = len(members)
        for field in ("own_text", "with_context"):
            a = [raters["rater_a"].loc[u, field] for u in members]
            b = [raters["rater_b"].loc[u, field] for u in members]
            both_yes = sum(x == y == "yes" for x, y in zip(a, b))
            any_yes = sum("yes" in (x, y) for x, y in zip(a, b))
            lo, hi = wilson(both_yes, n)
            rows.append({"stratum": stratum, "judged_on": field, "n": n,
                         "yes_rater_a": a.count("yes"), "yes_rater_b": b.count("yes"),
                         "yes_both": both_yes, "yes_both_share": round(both_yes / n, 3),
                         "yes_both_ci95_low": lo, "yes_both_ci95_high": hi, "yes_any": any_yes,
                         "no_both": sum(x == y == "no" for x, y in zip(a, b)),
                         "kappa_a_b": round(cohen_kappa(a, b), 3)})
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(REPORT, index=False, encoding="utf-8")
    MANIFEST.write_text(json.dumps({
        "script": Path(__file__).name, "script_sha256": sha256_of(Path(__file__)),
        "inputs": {p.name: sha256_of(p) for p in [SAMPLE, AUDIT_DIR / "blind.csv", AUDIT_DIR / "key.csv",
                                                  *[AUDIT_DIR / f"{r}.csv" for r in RATERS]]},
        "outputs": {REPORT.name: sha256_of(REPORT)},
        "note": "AI raters (not human); aggregates only"}, indent=2) + "\n", encoding="utf-8")
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    {"prepare": prepare, "summarize": summarize}[sys.argv[1]]()
