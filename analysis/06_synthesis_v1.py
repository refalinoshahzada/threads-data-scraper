"""TK3 stage 06: synthesis = topic model (stage 05) x sentiment (stage 04). What is the sentiment inside each topic?

Run: python analysis/06_synthesis_v1.py run
  unit_table       one row per unit: topic and sentiment label (annotated by the AI agents or predicted by IndoBERTweet)
  topic_sentiment  per topic and per policy aspect (groups of topics): number and share of positif / negatif / netral,
                   for all units and for subsets that check the picture (annotated only, predicted only, posts only,
                   replies only, without contested positives)
  association      chi-square and Cramer's V of topic x sentiment per subset (CI: bootstrap over whole threads)
  figures          heatmap topic x sentiment; sentiment by label source

The outlier topic is shown in the table but left out of the association and the heatmap. Labels are AI annotations or
model predictions, never human ground truth; the association is descriptive, not causal.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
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
PREDICTIONS = ROOT / "data/analysis/04_sentiment_v1/predictions.csv"
TOPICS = ROOT / "data/analysis/05_topics_v1/topics.csv"
SPLIT = ROOT / "data/analysis/03_annotation_v1/split.csv"
NAMES = ROOT / "analysis/topic_names_v1.json"
MANIFEST = ROOT / "metadata/analysis_06_synthesis_v1_run_manifest.json"
HELPERS = [Path(common.__file__), Path(charts.__file__), NAMES]
SUBSETS = {"all": lambda t: t,
           "annotated only": lambda t: t[t.source == "annotated"],
           "predicted only": lambda t: t[t.source == "predicted"],
           "posts only": lambda t: t[t.unit_type == "post"],
           "replies only": lambda t: t[t.unit_type == "reply"],
           "without contested positives": lambda t: t[~t.positive_contested]}


def build_unit_table(final: pd.DataFrame) -> pd.DataFrame:
    """Join sentiment and topic per unit."""
    pred = pd.read_csv(PREDICTIONS, dtype={"unit_id": str}, keep_default_na=False)
    top = pd.read_csv(TOPICS, dtype={"unit_id": str}).rename(columns={"prob": "topic_prob"})
    split = pd.read_csv(SPLIT, dtype=str, keep_default_na=False)
    names = json.loads(NAMES.read_text(encoding="utf-8"))
    table = final[["unit_id", "unit_type", "thread_root_id"]].merge(pred[["unit_id", "source", "label", "max_prob"]], on="unit_id", validate="one_to_one")
    table = table.merge(top, on="unit_id", validate="one_to_one")
    table["topic"] = table.topic.astype(str)
    table["topic_name"] = table.topic.map(names["names"])
    table["aspect"] = table.topic.map(names["aspects"])
    table["positive_contested"] = table.unit_id.isin(set(split[split.positive_contested.str.lower() == "true"].unit_id))
    if len(table) != len(final) or table.unit_id.duplicated().any() or table.topic_name.isna().any() or table.aspect.isna().any():
        raise ValueError("Join lost, duplicated or left units without a topic name")
    return table


def sentiment_counts(frame: pd.DataFrame, order: list[str], column: str = "topic_name") -> pd.DataFrame:
    """Rows = values of `column` in `order` (those present in the frame), columns = LABELS."""
    tab = pd.crosstab(frame[column], frame.label).reindex(columns=list(LABELS), fill_value=0)
    return tab.reindex([t for t in order if t in tab.index])


def topic_sentiment(table: pd.DataFrame, topic_order: list[str], aspect_order: list[str]) -> pd.DataFrame:
    """Sentiment counts and shares per topic and aspect, for every subset."""
    aspect_of = dict(zip(table.topic_name, table.aspect))
    rows = []
    for subset, pick in SUBSETS.items():
        frame = pick(table)
        by_topic = sentiment_counts(frame, topic_order)
        parts = (("topic", by_topic), ("aspect", sentiment_counts(frame, aspect_order, "aspect")),
                 ("all", pd.DataFrame([by_topic.sum()], index=["Semua unit"])))
        for level, tab in parts:
            for name, counts in tab.iterrows():
                n = int(counts.sum())
                rows.append({"subset": subset, "level": level, "name": name, "aspect": aspect_of.get(name, "") if level == "topic" else "",
                             "n": n, **{f"n_{c}": int(counts[c]) for c in LABELS}, **{f"pct_{c}": round(100 * counts[c] / n, 1) for c in LABELS}})
    return pd.DataFrame(rows)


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
    uniq, inverse = np.unique(frame.thread_root_id.to_numpy(), return_inverse=True)
    per = np.zeros((len(uniq), len(rows) * len(LABELS)))
    np.add.at(per, (inverse, codes), 1)
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(BOOTSTRAP):
        total = per[rng.integers(0, len(uniq), len(uniq))].sum(axis=0).reshape(len(rows), len(LABELS))
        values.append(cramers_v(total)[2])
    low, high = np.percentile(values, [2.5, 97.5])
    return round(float(low), 4), round(float(high), 4)


def association(table: pd.DataFrame, order: list[str]) -> pd.DataFrame:
    """Topic x sentiment association per subset."""
    rows = []
    for subset, pick in SUBSETS.items():
        frame = pick(table[table.topic != OUTLIER])
        chi2, p, v, dof, sparse = cramers_v(sentiment_counts(frame, order))
        low, high = bootstrap_v(frame, SEED + 6)
        rows.append({"subset": subset, "n": len(frame), "topics": frame.topic_name.nunique(), "chi2": round(chi2, 2), "dof": dof,
                     "p": float(f"{p:.3g}"), "cramers_v": round(v, 4), "v_ci_low": low, "v_ci_high": high,
                     "share_cells_expected_lt5": round(sparse, 3)})
    return pd.DataFrame(rows)


def stage_run() -> None:
    """Build the unit table, reports and figures."""
    _, final = common.load_corpus()
    table = build_unit_table(final)
    order = table.topic_name.value_counts().index.tolist()
    aspects = table.aspect.value_counts().index.tolist()
    DATA.mkdir(parents=True, exist_ok=True)
    unit_path = DATA / "unit_table.csv"
    table.to_csv(unit_path, index=False)
    reports = {"topic_sentiment": topic_sentiment(table, order, aspects), "association": association(table, order)}
    paths = []
    for name, frame in reports.items():
        path = REPORTS / f"{PREFIX}_{name}.csv"
        frame.to_csv(path, index=False)
        paths.append(path)

    main = reports["topic_sentiment"].query("subset == 'all' and level == 'topic'").set_index("name")
    outlier_name = table.loc[table.topic == OUTLIER, "topic_name"].iloc[0]
    topics = [t for t in order if t != outlier_name]
    heatmap = FIGURES / "tk3_06_topic_sentiment_heatmap.svg"
    charts.heatmap_svg(heatmap, "Sentimen per topik (persen baris dan jumlah unit)", topics, list(LABELS),
                       [[main.loc[t, f"pct_{c}"] for c in LABELS] for t in topics], [[int(main.loc[t, f"n_{c}"]) for c in LABELS] for t in topics],
                       note="unit outlier dikeluarkan; gabungan label anotasi dan prediksi; hubungan deskriptif, bukan sebab-akibat")
    totals = reports["topic_sentiment"].query("level == 'all'").set_index("subset")
    groups = {"annotated only": "annotated", "predicted only": "predicted", "all": "gabungan"}
    by_source = FIGURES / "tk3_06_sentiment_by_source.svg"
    charts.stacked_bar_svg(by_source, "Sebaran sentimen menurut sumber label (%)", list(groups.values()),
                           {c: [float(totals.loc[g, f"pct_{c}"]) for g in groups] for c in LABELS}, ylabel="% unit",
                           note="annotated = label anotasi AI (853); predicted = label model IndoBERTweet (2.560); gabungan = 3.413")
    common.write_manifest(MANIFEST, Path(__file__), HELPERS, [common.FINAL, PREDICTIONS, TOPICS, SPLIT],
                          {"version": VERSION, "stage": "run", "seed": SEED, "bootstrap": BOOTSTRAP,
                           "association": "chi-square without continuity correction; Cramer's V; cluster bootstrap by thread_root_id"},
                          [unit_path, *paths, heatmap, by_source],
                          {"units": len(table), "annotated": int((table.source == "annotated").sum()),
                           "predicted": int((table.source == "predicted").sum())})
    print(reports["association"].to_string(index=False))
    print(reports["topic_sentiment"].query("subset == 'all'")[["level", "name", "n", "pct_positif", "pct_negatif", "pct_netral"]].to_string(index=False))


if __name__ == "__main__":
    if sys.argv[1:] != ["run"]:
        sys.exit(__doc__)
    stage_run()
