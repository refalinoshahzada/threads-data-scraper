"""TK3 stage 08: sensitivity of the sentiment distribution to the units removed as campaign posts.

Run: python analysis/08_campaign_sensitivity_v1.py run
  Units flagged as hashtag-campaign (#jagaindonesia / #gizidanpendidikan) are removed from the corpus in
  preprocessing. Here the campaign units that would otherwise have passed every other rule (kept after de-duplication,
  not the bot account, own text names MBG/BGN) are labelled with the stage-04 IndoBERTweet ensemble and compared with
  the main corpus. Sentiment of these units is a model prediction only (no annotation), and the model was trained
  on organic units, so the figures are indicative.

Reports hold aggregates only; per-unit predictions stay under data/analysis/.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

try:
    import torch  # noqa: F401
except (ImportError, OSError):
    pass

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tk3_common as common  # noqa: E402

VERSION = "1.0"
ROOT = common.ROOT
DATA = ROOT / "data/analysis/08_campaign_sensitivity_v1"
REPORTS = ROOT / "reports"
PREFIX = "tk3_08_campaign_sensitivity_v1"
LABELS = ("positif", "negatif", "netral")
PREDICTIONS = ROOT / "data/analysis/04_sentiment_v1/predictions.csv"
FINETUNE_MANIFEST = ROOT / "metadata/analysis_04_sentiment_v1_finetune_manifest.json"
SENTIMENT_SCRIPT = Path(__file__).resolve().parent / "04_sentiment_v1.py"
PREPROCESS_SCRIPT = ROOT / "preprocessing/preprocess_v3.py"
MANIFEST = ROOT / "metadata/analysis_08_campaign_sensitivity_v1_run_manifest.json"
HELPERS = [Path(common.__file__), SENTIMENT_SCRIPT, PREPROCESS_SCRIPT, FINETUNE_MANIFEST]
SPIKE_DAY = "2026-09-30"


def load_module(name: str, path: Path):
    """Import a script file as a module."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson 95% interval of a proportion."""
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return round(float(centre - half), 4), round(float(centre + half), 4)


def campaign_units(full: pd.DataFrame) -> pd.DataFrame:
    """Campaign-flagged units that every other rule would have kept (same rules as in_final, campaign flag ignored)."""
    return full[full.in_all & full.flag_campaign & ~full.flag_not_relevant & ~full.flag_bot].copy()


def predict_campaign(units: pd.DataFrame, pre) -> np.ndarray:
    """Ensemble probabilities for the campaign units."""
    sent = load_module("sentiment04", SENTIMENT_SCRIPT)
    chosen_lr = float(json.loads(FINETUNE_MANIFEST.read_text(encoding="utf-8"))["parameters"]["chosen_learning_rate"])
    spec = sent.model_spec()
    torch, tok_cls, model_cls = sent.load_transformers()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = tok_cls.from_pretrained(spec["id"], revision=spec["revision"])
    texts = units.text_clean.map(pre.model_text).tolist()
    probs = []
    for seed in sent.FINETUNE["seeds"]:
        model = model_cls.from_pretrained(spec["id"], revision=spec["revision"], num_labels=len(LABELS)).to(device)
        model.load_state_dict(torch.load(sent.weights_file(chosen_lr, seed), map_location=device))
        probs.append(sent.infer(model, tokenizer, texts, torch, device, sent.FINETUNE["max_length"]))
        del model
        torch.cuda.empty_cache()
    return np.mean(probs, axis=0)


def share_rows(group: str, labels: pd.Series) -> list[dict]:
    """Label counts and shares with intervals."""
    rows = []
    for label in LABELS:
        k = int((labels == label).sum())
        low, high = wilson(k, len(labels))
        rows.append({"group": group, "label": label, "n": k, "total": len(labels), "share": round(k / len(labels), 4),
                     "ci_low": low, "ci_high": high})
    return rows


def stage_run() -> None:
    """Predict campaign units and compare with the main corpus."""
    full, final = common.load_corpus()
    pre = load_module("preprocess_v3", PREPROCESS_SCRIPT)
    units = campaign_units(full)
    proba = predict_campaign(units, pre)
    units = units.assign(label=np.array(LABELS)[proba.argmax(axis=1)], max_prob=proba.max(axis=1),
                         **{f"p_{c}": proba[:, i].round(6) for i, c in enumerate(LABELS)})
    units["date_wib"] = units.created.dt.strftime("%Y-%m-%d")
    main = pd.read_csv(PREDICTIONS, dtype={"unit_id": str}, keep_default_na=False)
    DATA.mkdir(parents=True, exist_ok=True)
    private = DATA / "campaign_predictions.csv"
    units[["unit_id", "unit_type", "date_wib", "label", "max_prob", *[f"p_{c}" for c in LABELS]]].to_csv(private, index=False)
    spike = units[units.date_wib == SPIKE_DAY]
    rows = (share_rows("campaign_units", units.label) + share_rows("campaign_units_30_sep", spike.label)
            + share_rows("campaign_units_other_days", units[units.date_wib != SPIKE_DAY].label)
            + share_rows("main_corpus", main.label)
            + share_rows("main_plus_campaign", pd.concat([main.label, units.label], ignore_index=True)))
    distribution = pd.DataFrame(rows)
    hashtags = units.text_clean.str.lower()
    profile = pd.DataFrame([
        {"measure": "campaign_units", "value": len(units)},
        {"measure": "posts", "value": int((units.unit_type == "post").sum())},
        {"measure": "on_30_september", "value": len(spike)},
        {"measure": "distinct_authors", "value": int(units.author_hash.nunique())},
        {"measure": "with_#jagaindonesia", "value": int(hashtags.str.contains("#jagaindonesia").sum())},
        {"measure": "with_#gizidanpendidikan", "value": int(hashtags.str.contains("#gizidanpendidikan").sum())},
        {"measure": "mean_max_prob", "value": round(float(units.max_prob.mean()), 4)},
        {"measure": "share_max_prob_below_0.6", "value": round(float((units.max_prob < 0.6).mean()), 4)},
    ])
    outputs = {"distribution": distribution, "profile": profile}
    paths = []
    for name, table in outputs.items():
        path = REPORTS / f"{PREFIX}_{name}.csv"
        table.to_csv(path, index=False)
        paths.append(path)
    common.write_manifest(MANIFEST, Path(__file__), HELPERS, [common.FINAL, common.INTERIM, PREDICTIONS],
                          {"version": VERSION, "stage": "run", "rule": "in_all & flag_campaign & relevant (own mention) & not bot",
                           "model": "IndoBERTweet 3-seed ensemble from stage 04 (weights read from runs/)"},
                          [private, *paths], {"campaign_units": len(units), "main_corpus": len(main)})
    print(profile.to_string(index=False))
    print(distribution.to_string(index=False))


STAGES = {"run": stage_run}

if __name__ == "__main__":
    STAGES[sys.argv[1]]()
