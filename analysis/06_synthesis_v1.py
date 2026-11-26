"""TK3 stage 06: synthesis for RQ1-RQ3 over the 3,413 corpus units.

Run: python analysis/06_synthesis_v1.py run
  unit_table   one row per unit: sentiment (annotated or predicted), topic, descriptive attributes (private)
  RQ1          sentiment distribution: annotated 853, predicted 2,560, combined 3,413 (+ confusion-matrix correction)
  RQ2          topic prevalence overall and per ISO week
  RQ3          topic x sentiment table, chi-square and Cramer's V (cluster bootstrap by thread), heatmap
  sensitivity  alternative subsets of the same analysis

Annotated and predicted labels are always shown separately next to the combined figure. Labels are AI annotations
(annotated) or model predictions; neither is human ground truth. Associations are descriptive, not causal.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import nnls
from scipy.stats import chi2_contingency

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tk3_charts as charts  # noqa: E402
import tk3_common as common  # noqa: E402

VERSION = "1.0"
ROOT = common.ROOT
DATA = ROOT / "data/analysis/06_synthesis_v1"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
PREFIX = "tk3_06_synthesis_v1"
LABELS = ("positif", "negatif", "netral")
SEED = 20261201
BOOTSTRAP = 1000
OUTLIER = "-1"
FINAL_MODEL = "indobertweet_ensemble"
PREDICTIONS = ROOT / "data/analysis/04_sentiment_v1/predictions.csv"
TOPICS = ROOT / "data/analysis/05_topics_v1/topics.csv"
NAMES = ROOT / "analysis/topic_names_v1.json"
SPLIT = ROOT / "data/analysis/03_annotation_v1/split.csv"
CONFUSION = REPORTS / "tk3_04_sentiment_v1_finetune_confusion.csv"
MANIFEST = ROOT / "metadata/analysis_06_synthesis_v1_run_manifest.json"
HELPERS = [Path(common.__file__), Path(charts.__file__), NAMES]


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return round(float(centre - half), 4), round(float(centre + half), 4)


def build_unit_table(final: pd.DataFrame) -> pd.DataFrame:
    pred = pd.read_csv(PREDICTIONS, dtype={"unit_id": str}, keep_default_na=False)
    top = pd.read_csv(TOPICS, dtype={"unit_id": str})
    split = pd.read_csv(SPLIT, dtype=str, keep_default_na=False)
    names = json.loads(NAMES.read_text(encoding="utf-8"))["names"]
    table = final[["unit_id", "unit_type", "thread_root_id", "created_at_wib", "flag_short_text"]].copy()
    table["flag_short_text"] = table.flag_short_text.str.lower().isin(["true", "1"])
    created = pd.to_datetime(table.created_at_wib, utc=True).dt.tz_convert("Asia/Jakarta")
    table["date_wib"] = created.dt.strftime("%Y-%m-%d")
    table["week"] = created.dt.strftime("%G-W%V")
    n0 = len(table)
    table = table.merge(pred[["unit_id", "source", "label", "label_model", "p_positif", "p_negatif", "p_netral", "max_prob"]], on="unit_id", validate="one_to_one")
    table = table.merge(top.rename(columns={"prob": "topic_prob"}), on="unit_id", validate="one_to_one")
    table["topic"] = table.topic.astype(str)
    table["topic_name"] = table.topic.map(names)
    contested = set(split[split.positive_contested.str.lower() == "true"].unit_id)
    table["positive_contested"] = table.unit_id.isin(contested)
    if len(table) != n0 or table.unit_id.duplicated().any() or table.topic_name.isna().any():
        raise ValueError("Join lost, duplicated or left units without a topic name")
    return table


def distribution(table: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for group, frame in (("annotated", table[table.source == "annotated"]), ("predicted", table[table.source == "predicted"]), ("combined", table)):
        for label in LABELS:
            k = int((frame.label == label).sum())
            low, high = wilson(k, len(frame))
            rows.append({"group": group, "label": label, "n": k, "total": len(frame), "share": round(k / len(frame), 4), "ci_low": low, "ci_high": high})
    return pd.DataFrame(rows)


def correct_prevalence(observed: np.ndarray, matrix: np.ndarray) -> np.ndarray:
    """Solve matrix.T @ pi = observed (matrix rows = true class, columns = predicted class) with pi >= 0, pi sums to 1."""
    pi, _ = nnls(matrix.T, observed)
    return pi / pi.sum()


def correction_table(table: pd.DataFrame) -> pd.DataFrame:
    conf = pd.read_csv(CONFUSION)
    conf = conf[(conf.model == FINAL_MODEL) & (conf.partition == "validation")].set_index("true").loc[list(LABELS)]
    matrix = conf[[f"pred_{c}" for c in LABELS]].to_numpy(dtype=float)
    matrix = matrix / matrix.sum(axis=1, keepdims=True)
    predicted = table[table.source == "predicted"]
    observed = np.array([(predicted.label == c).mean() for c in LABELS])
    corrected = correct_prevalence(observed, matrix)
    annotated = table[table.source == "annotated"]
    combined = (corrected * len(predicted) + np.array([(annotated.label == c).sum() for c in LABELS])) / len(table)
    return pd.DataFrame([{"label": c, "predicted_observed": round(observed[i], 4), "predicted_corrected": round(corrected[i], 4),
                          "combined_observed": round(float((table.label == c).mean()), 4), "combined_corrected": round(float(combined[i]), 4)}
                         for i, c in enumerate(LABELS)])


def crosstab(frame: pd.DataFrame) -> pd.DataFrame:
    tab = pd.crosstab(frame.topic_name, frame.label).reindex(columns=list(LABELS), fill_value=0)
    return tab.loc[(tab.sum(axis=1) > 0)]


def cramers_v(tab: pd.DataFrame | np.ndarray) -> tuple[float, float, float, int, float]:
    """Return (chi2, p, Cramer's V, dof, share of cells with expected count < 5); empty rows/columns are dropped."""
    arr = np.asarray(tab, dtype=float)
    arr = arr[arr.sum(axis=1) > 0][:, arr.sum(axis=0) > 0]
    chi2, p, dof, expected = chi2_contingency(arr, correction=False)
    v = float(np.sqrt(chi2 / (arr.sum() * (min(arr.shape) - 1))))
    return float(chi2), float(p), v, int(dof), float((expected < 5).mean())


def bootstrap_v(frame: pd.DataFrame, seed: int) -> tuple[float, float]:
    """Percentile CI of Cramer's V, resampling whole threads (units in a thread are not independent)."""
    rows = sorted(frame.topic_name.unique())
    codes = (frame.topic_name.map({r: i for i, r in enumerate(rows)}) * len(LABELS) + frame.label.map({c: i for i, c in enumerate(LABELS)})).to_numpy()
    clusters = frame.thread_root_id.to_numpy()
    uniq, inverse = np.unique(clusters, return_inverse=True)
    per = np.zeros((len(uniq), len(rows) * len(LABELS)))
    np.add.at(per, (inverse, codes), 1)
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(BOOTSTRAP):
        total = per[rng.integers(0, len(uniq), len(uniq))].sum(axis=0).reshape(len(rows), len(LABELS))
        values.append(cramers_v(total)[2])
    low, high = np.percentile(values, [2.5, 97.5])
    return round(float(low), 4), round(float(high), 4)


def association_row(name: str, frame: pd.DataFrame, seed: int) -> dict:
    tab = crosstab(frame)
    chi2, p, v, dof, sparse = cramers_v(tab)
    low, high = bootstrap_v(frame, seed)
    return {"subset": name, "n": len(frame), "topics": len(tab), "chi2": round(chi2, 2), "dof": dof, "p": float(f"{p:.3g}"),
            "cramers_v": round(v, 4), "v_ci_low": low, "v_ci_high": high, "share_cells_expected_lt5": round(sparse, 3)}


def scenarios(table: pd.DataFrame) -> dict[str, pd.DataFrame]:
    keep = table[table.topic != OUTLIER]
    return {"all (outlier topic excluded)": keep,
            "all (outlier topic as a row)": table,
            "annotated only": keep[keep.source == "annotated"],
            "predicted only": keep[keep.source == "predicted"],
            "without units under 5 words": keep[~keep.flag_short_text],
            "without 30 September": keep[keep.date_wib != "2026-09-30"],
            "posts only": keep[keep.unit_type == "post"],
            "replies only": keep[keep.unit_type == "reply"],
            "without contested positives": keep[~keep.positive_contested]}


def stage_run() -> None:
    _, final = common.load_corpus()
    table = build_unit_table(final)
    DATA.mkdir(parents=True, exist_ok=True)
    unit_path = DATA / "unit_table.csv"
    table.to_csv(unit_path, index=False)
    out = {}
    out["rq1_distribution"] = distribution(table)
    out["rq1_correction"] = correction_table(table)
    size = table.topic_name.value_counts()
    prevalence = pd.DataFrame({"topic_name": size.index, "n": size.values, "share": (size / len(table)).round(4).values})
    prevalence["ci_low"], prevalence["ci_high"] = zip(*[wilson(int(k), len(table)) for k in prevalence.n])
    out["rq2_topic_prevalence"] = prevalence
    weekly = pd.crosstab(table.week, table.topic_name)
    out["rq2_topic_weekly"] = weekly.div(weekly.sum(axis=1), axis=0).round(4).assign(n=weekly.sum(axis=1)).reset_index()
    main = scenarios(table)["all (outlier topic excluded)"]
    tab = crosstab(main)
    pct = tab.div(tab.sum(axis=1), axis=0) * 100
    cross = pd.concat({"n": tab, "row_pct": pct.round(1)}, axis=1)
    cross.columns = [f"{a}_{b}" for a, b in cross.columns]
    out["rq3_crosstab"] = cross.reset_index()
    sens, shares = [], []
    for name, frame in scenarios(table).items():
        sens.append(association_row(name, frame, SEED + 6))
        shares.append({"subset": name, "n": len(frame), **{c: round(float((frame.label == c).mean()), 4) for c in LABELS}})
    out["rq3_association"] = pd.DataFrame(sens)
    out["sensitivity_label_shares"] = pd.DataFrame(shares)
    paths = []
    for name, frame in out.items():
        path = REPORTS / f"{PREFIX}_{name}.csv"
        frame.to_csv(path, index=False)
        paths.append(path)
    dist = out["rq1_distribution"]
    figs = [FIGURES / f"tk3_06_rq1_distribution.svg", FIGURES / "tk3_06_rq2_topics.svg", FIGURES / "tk3_06_rq3_heatmap.svg"]
    groups = ["annotated", "predicted", "combined"]
    charts.stacked_bar_svg(figs[0], "RQ1: sebaran sentimen menurut sumber label (%)", groups,
                           {c: [round(100 * float(dist[(dist.group == g) & (dist.label == c)].share.iloc[0]), 1) for g in groups] for c in LABELS},
                           ylabel="% unit", note="annotated = label anotasi AI (853); predicted = label model IndoBERTweet (2.560); combined = 3.413")
    charts.hbar_svg(figs[1], "RQ2: prevalensi topik (% dari 3.413 unit)", prevalence.topic_name.tolist(), (100 * prevalence.share).round(1).tolist(),
                    note="topik BERTopic (min_topic_size 80); outlier dilaporkan apa adanya")
    charts.heatmap_svg(figs[2], "RQ3: sentimen per topik (persen baris dan jumlah unit)", tab.index.tolist(), list(LABELS),
                       pct.to_numpy().tolist(), tab.to_numpy().astype(int).tolist(),
                       note="unit outlier dikeluarkan; gabungan label anotasi dan prediksi; hubungan deskriptif, bukan sebab-akibat")
    common.write_manifest(MANIFEST, Path(__file__), HELPERS, [common.FINAL, PREDICTIONS, TOPICS, SPLIT, CONFUSION],
                          {"version": VERSION, "stage": "run", "seed": SEED, "bootstrap": BOOTSTRAP, "final_model": FINAL_MODEL,
                           "association": "chi-square without continuity correction; Cramer's V; cluster bootstrap by thread_root_id"},
                          [unit_path, *paths, *figs], {"units": len(table), "annotated": int((table.source == "annotated").sum()),
                                                       "predicted": int((table.source == "predicted").sum())})
    for name in ("rq1_distribution", "rq1_correction", "rq3_association", "sensitivity_label_shares"):
        print(name)
        print(out[name].to_string(index=False))


STAGES = {"run": stage_run}

if __name__ == "__main__":
    STAGES[sys.argv[1]]()
