"""TK3 stage 07: error analysis of the IndoBERTweet ensemble (stage 04), read on the validation partition.

Run: python analysis/07_error_analysis_v1.py run
  - confusion matrices (validation for the analysis, test only as the already-reported final figure)
  - error rate by true class and unit type, and by model confidence
  - qualitative categories of every validation error, assigned by reading the units (single AI reader) and stored in
    data/analysis/07_error_analysis_v1/error_categories.csv; the script stops if an error has no category

The test partition is displayed only as a confusion matrix of the evaluation already made in stage 04; errors are
read on validation so that nothing learned here tunes the model. Reports hold aggregates and paraphrased category
descriptions only; no post text.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tk3_charts as charts  # noqa: E402
import tk3_common as common  # noqa: E402

VERSION = "1.0"
ROOT = common.ROOT
DATA = ROOT / "data/analysis/07_error_analysis_v1"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
PREFIX = "tk3_07_error_analysis_v1"
LABELS = ("positif", "negatif", "netral")
PROBS = ROOT / "data/analysis/04_sentiment_v1/finetune_probs.csv"
SPLIT = ROOT / "data/analysis/03_annotation_v1/split.csv"
CATEGORY_FILE = DATA / "error_categories.csv"
MANIFEST = ROOT / "metadata/analysis_07_error_analysis_v1_run_manifest.json"
HELPERS = [Path(common.__file__), Path(charts.__file__)]
CONFIDENCE_BINS = (0.0, 0.6, 0.8, 0.9, 1.0001)
CATEGORIES = {
    "bantahan_pro": "Dukungan ditulis sebagai bantahan atas kritik (membahas pemotongan anggaran pendidikan); kosakata kritik membuat model memberi negatif",
    "kritik_tersirat": "Kritik disampaikan lewat fakta, angka, atau sindiran halus tanpa kata bernada negatif; model memberi netral",
    "netral_berkata_kritik": "Pertanyaan atau penjelasan netral yang memuat kosakata pemangkasan atau pendidikan; model memberi negatif",
    "berita_tersirat_positif": "Teks berformat berita atau angka dengan sikap mendukung yang tersirat; model memberi netral",
}


def ensemble(final: pd.DataFrame) -> pd.DataFrame:
    """Mean of the per-seed probabilities per unit."""
    probs = pd.read_csv(PROBS, dtype={"unit_id": str})
    mean = probs.groupby("unit_id")[[f"p_{c}" for c in LABELS]].mean()
    return final[["unit_id", "unit_type", "text_model"]].join(mean, on="unit_id", validate="one_to_one")


def with_predictions(frame: pd.DataFrame) -> pd.DataFrame:
    """Add predicted label, confidence and error flag."""
    p = frame[[f"p_{c}" for c in LABELS]].to_numpy()
    out = frame.copy()
    out["pred"] = np.array(LABELS)[p.argmax(axis=1)]
    out["confidence"] = p.max(axis=1)
    out["error"] = out.pred != out.label
    words = out.text_model.str.replace("HTTPURL", " ").str.replace("@USER", " ").str.findall(r"[^\W\d_]+").str.len()
    out["n_words"] = words
    return out


def class_type_table(frame: pd.DataFrame) -> pd.DataFrame:
    """Error rate by true class and unit type."""
    rows = []
    for by, value in [("all", None)] + [("unit_type", t) for t in sorted(frame.unit_type.unique())]:
        part = frame if value is None else frame[frame.unit_type == value]
        for label in LABELS + ("all",):
            g = part if label == "all" else part[part.label == label]
            rows.append({"group": value or "all", "true_label": label, "n": len(g), "errors": int(g.error.sum()),
                         "error_rate": round(float(g.error.mean()), 4) if len(g) else float("nan")})
    return pd.DataFrame(rows)


def confidence_table(frame: pd.DataFrame) -> pd.DataFrame:
    """Error rate by confidence bin."""
    bins = pd.cut(frame.confidence, list(CONFIDENCE_BINS), right=False)
    rows = [{"confidence": f"{b.left:g}-{min(b.right, 1):g}", "n": len(g), "errors": int(g.error.sum()),
             "error_rate": round(float(g.error.mean()), 4)} for b, g in frame.groupby(bins, observed=True)]
    rows.append({"confidence": "mean confidence correct vs error", "n": len(frame),
                 "errors": int(frame.error.sum()), "error_rate": float("nan"),
                 "mean_correct": round(float(frame[~frame.error].confidence.mean()), 4),
                 "mean_error": round(float(frame[frame.error].confidence.mean()), 4)})
    return pd.DataFrame(rows)


def category_table(errors: pd.DataFrame) -> pd.DataFrame:
    """Summary of the error categories."""
    table = errors.groupby("category").agg(n=("unit_id", "size"),
                                           true_labels=("label", lambda s: "/".join(sorted(set(s)))),
                                           predicted_labels=("pred", lambda s: "/".join(sorted(set(s)))),
                                           mean_confidence=("confidence", "mean")).reset_index()
    table["mean_confidence"] = table.mean_confidence.round(4)
    table["description"] = table.category.map(CATEGORIES)
    return table.sort_values("n", ascending=False)


def confusion(frame: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Confusion counts and row percentages."""
    counts = pd.crosstab(frame.label, frame.pred).reindex(index=list(LABELS), columns=list(LABELS), fill_value=0).to_numpy()
    pct = counts / np.maximum(counts.sum(axis=1, keepdims=True), 1) * 100
    return counts, pct


def attach_categories(errors: pd.DataFrame) -> pd.DataFrame:
    """Attach the read error category to each validation error."""
    cats = pd.read_csv(CATEGORY_FILE, dtype=str)
    unknown = set(cats.category) - set(CATEGORIES)
    if unknown:
        raise ValueError(f"Unknown categories: {sorted(unknown)}")
    if set(cats.unit_id) != set(errors.unit_id) or cats.unit_id.duplicated().any():
        raise ValueError("error_categories.csv must hold exactly one category per validation error")
    return errors.merge(cats, on="unit_id", validate="one_to_one")


def stage_run() -> None:
    """Analyse validation errors and write reports and confusion figures."""
    _, final = common.load_corpus()
    scored = ensemble(final)
    split = pd.read_csv(SPLIT, dtype=str, keep_default_na=False)
    frames = {part: with_predictions(split[split.partition == part][["unit_id", "label"]].merge(scored, on="unit_id", validate="one_to_one"))
              for part in ("validation", "test")}
    val = frames["validation"]
    errors = attach_categories(val[val.error])
    DATA.mkdir(parents=True, exist_ok=True)
    private = DATA / "validation_errors.csv"
    errors[["unit_id", "unit_type", "label", "pred", "confidence", "n_words", "category"]].round(4).to_csv(private, index=False)
    outputs = {"by_class_type": class_type_table(val), "confidence": confidence_table(val),
               "categories": category_table(errors)}
    paths = []
    for name, table in outputs.items():
        path = REPORTS / f"{PREFIX}_{name}.csv"
        table.to_csv(path, index=False)
        paths.append(path)
    figures = []
    for part, frame in frames.items():
        counts, pct = confusion(frame)
        figure = FIGURES / f"tk3_07_confusion_{part}.svg"
        charts.heatmap_svg(figure, f"Confusion matrix IndoBERTweet ({part}, n = {len(frame)})",
                           [f"benar: {c}" for c in LABELS], [f"prediksi: {c}" for c in LABELS], pct.tolist(), counts.tolist(),
                           note="persen baris dan jumlah unit; label benar = anotasi AI; ansambel 3 seed")
        figures.append(figure)
    common.write_manifest(MANIFEST, Path(__file__), HELPERS, [common.FINAL, common.INTERIM, PROBS, SPLIT, CATEGORY_FILE],
                          {"version": VERSION, "stage": "run", "categories": CATEGORIES, "confidence_bins": CONFIDENCE_BINS,
                           "reader": "single AI reader; categories assigned by reading the validation errors"},
                          [private, *paths, *figures],
                          {"validation": len(val), "validation_errors": len(errors), "test": len(frames["test"])})
    print(f"validation: {len(val)} units, {len(errors)} errors, accuracy {1 - val.error.mean():.3f}")
    for name in ("by_class_type", "confidence", "categories"):
        print(outputs[name].drop(columns=["description"], errors="ignore").to_string(index=False))


STAGES = {"run": stage_run}

if __name__ == "__main__":
    STAGES[sys.argv[1]]()
