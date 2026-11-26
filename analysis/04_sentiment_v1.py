"""TK3 stage 04: sentiment model trained on the annotated 25% and applied to the other 75%.

Run: python analysis/04_sentiment_v1.py <stage>
  baseline   TF-IDF + class-weighted logistic regression; configuration chosen on validation only,
             test evaluated once for the chosen configuration
  finetune   IndoBERTweet fine-tune: learning rate x 3 seeds, best epoch by validation macro-F1, weights in runs/;
             the three seeds of the chosen learning rate form the ensemble (probabilities averaged)
  predict    label all 3,413 units with the IndoBERTweet ensemble (CHOSEN_MODEL, a team decision; validation
             scores of both models are written to the manifest): annotated units keep their annotation, the rest get the model label

Run finetune/predict with the cache of the pinned models (HF_HOME, see analysis/ml_models.json); the CUDA
packages are in requirements-analysis.txt. GPU training is not bit-reproducible; what is reproduced exactly is
predict from the saved per-seed probabilities, and the weights are hashed in the manifest.

Labels are AI annotations (stage 03), never human ground truth. Per-unit outputs stay under data/analysis/;
reports contain aggregates only.
"""
from __future__ import annotations

import sys
from pathlib import Path

try:  # on Windows torch must load before pandas/scikit-learn, otherwise its DLLs fail to initialise
    import torch  # noqa: F401
except (ImportError, OSError):  # baseline, predict and the tests need no torch; finetune imports it again and fails loudly
    pass

import numpy as np
import pandas as pd
import scipy.sparse as sp
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_recall_fscore_support

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tk3_common as common  # noqa: E402

VERSION = "1.0"
ROOT = common.ROOT
DATA = ROOT / "data/analysis/04_sentiment_v1"
SPLIT = ROOT / "data/analysis/03_annotation_v1/split.csv"
REPORTS = ROOT / "reports"
PREFIX = "tk3_04_sentiment_v1"
LABELS = ("positif", "negatif", "netral")
SEED = 20261201
BOOTSTRAP = 1000
GRID = {"features": ("word", "word_char"), "C": (0.1, 0.3, 1.0, 3.0, 10.0)}
HELPERS = [Path(common.__file__)]
MODELS = ROOT / "analysis/ml_models.json"
RUNS = ROOT / "runs/tk3_04_sentiment_v1"
EXPERIMENT_LOG = ROOT / "experiments/experiment_log.csv"
FINETUNE = {"learning_rates": (2e-5, 3e-5, 5e-5), "seeds": (SEED, SEED + 1, SEED + 2), "batch_size": 16,
            "max_epochs": 5, "patience": 2, "warmup_ratio": 0.1, "weight_decay": 0.01, "max_length": 128}
DEFAULT_HF_HOME = Path("D:/# Download/tk3_ml/hf_home")
LOW_CONFIDENCE = 0.6
CHOSEN_MODEL = "indobertweet_ensemble"  # team decision; validation scores of both models are reported next to it


def manifest_path(stage: str) -> Path:
    return ROOT / f"metadata/analysis_04_sentiment_v1_{stage}_manifest.json"


def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (final corpus with text_model, labeled rows with partition)."""
    _, final = common.load_corpus()
    split = pd.read_csv(SPLIT, dtype=str, keep_default_na=False)
    labeled = split.merge(final[["unit_id", "unit_type", "text_model"]], on="unit_id", validate="one_to_one")
    return final, labeled


def vectorizers(features: str) -> list[TfidfVectorizer]:
    word = TfidfVectorizer(analyzer="word", ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    if features == "word":
        return [word]
    return [word, TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True)]


def fit_model(train: pd.DataFrame, features: str, c: float):
    """Fit vectorizers and classifier on the train rows only."""
    vecs = vectorizers(features)
    x = sp.hstack([v.fit_transform(train.text_model) for v in vecs]).tocsr()
    clf = LogisticRegression(C=c, class_weight="balanced", max_iter=2000, solver="lbfgs", random_state=SEED)
    clf.fit(x, train.label)
    return vecs, clf


def predict_proba(model, texts: pd.Series) -> np.ndarray:
    """Class probabilities in LABELS order."""
    vecs, clf = model
    x = sp.hstack([v.transform(texts) for v in vecs]).tocsr()
    proba = clf.predict_proba(x)
    return proba[:, [list(clf.classes_).index(c) for c in LABELS]]


def to_labels(proba: np.ndarray) -> np.ndarray:
    return np.array(LABELS)[proba.argmax(axis=1)]


def macro_f1(y_true, y_pred) -> float:
    return float(f1_score(y_true, y_pred, labels=list(LABELS), average="macro", zero_division=0))


def select_config(train: pd.DataFrame, validation: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """Grid search scored on validation macro-F1. The test partition is never passed in."""
    rows = []
    for features in GRID["features"]:
        for c in GRID["C"]:
            model = fit_model(train, features, c)
            pred = to_labels(predict_proba(model, validation.text_model))
            rows.append({"features": features, "C": c, "validation_macro_f1": round(macro_f1(validation.label, pred), 4)})
    grid = pd.DataFrame(rows)
    best = grid.sort_values(["validation_macro_f1", "C"], ascending=[False, True]).iloc[0]
    return {"features": best.features, "C": float(best.C)}, grid


def bootstrap_ci(y_true: np.ndarray, y_pred: np.ndarray, seed: int) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    n = len(y_true)
    scores = [macro_f1(y_true[i], y_pred[i]) for i in (rng.integers(0, n, n) for _ in range(BOOTSTRAP))]
    low, high = np.percentile(scores, [2.5, 97.5])
    return round(float(low), 4), round(float(high), 4)


def metric_rows(name: str, part: str, y_true: np.ndarray, y_pred: np.ndarray, seed: int) -> list[dict]:
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=list(LABELS), zero_division=0)
    rows = [{"model": name, "partition": part, "class": c, "precision": round(p[i], 4), "recall": round(r[i], 4),
             "f1": round(f[i], 4), "support": int(s[i])} for i, c in enumerate(LABELS)]
    low, high = bootstrap_ci(y_true, y_pred, seed)
    rows.append({"model": name, "partition": part, "class": "macro", "precision": round(float(p.mean()), 4),
                 "recall": round(float(r.mean()), 4), "f1": round(macro_f1(y_true, y_pred), 4), "support": int(s.sum()),
                 "f1_ci_low": low, "f1_ci_high": high})
    return rows


def confusion_rows(name: str, part: str, y_true: np.ndarray, y_pred: np.ndarray) -> list[dict]:
    matrix = confusion_matrix(y_true, y_pred, labels=list(LABELS))
    return [{"model": name, "partition": part, "true": t, **{f"pred_{c}": int(matrix[i, j]) for j, c in enumerate(LABELS)}}
            for i, t in enumerate(LABELS)]


def stage_baseline() -> None:
    final, labeled = load_data()
    parts = {p: labeled[labeled.partition == p].reset_index(drop=True) for p in ("train", "validation", "test")}
    config, grid = select_config(parts["train"], parts["validation"])
    model = fit_model(parts["train"], config["features"], config["C"])
    name = "tfidf_logreg"
    metrics, confusion = [], []
    for part in ("train", "validation", "test"):
        pred = to_labels(predict_proba(model, parts[part].text_model))
        truth = parts[part].label.to_numpy()
        metrics += metric_rows(name, part, truth, pred, SEED + 4)
        confusion += confusion_rows(name, part, truth, pred)
    proba = predict_proba(model, final.text_model)
    labeled_label = labeled.set_index("unit_id").label
    out = pd.DataFrame({"unit_id": final.unit_id, "source": np.where(final.unit_id.isin(labeled_label.index), "annotated", "predicted"),
                        "label_annotated": final.unit_id.map(labeled_label).fillna(""),
                        "label_model": to_labels(proba), **{f"p_{c}": proba[:, i].round(6) for i, c in enumerate(LABELS)}})
    DATA.mkdir(parents=True, exist_ok=True)
    out_path = DATA / "baseline_predictions.csv"
    out.to_csv(out_path, index=False)
    paths = {"grid": REPORTS / f"{PREFIX}_baseline_grid.csv", "metrics": REPORTS / f"{PREFIX}_baseline_metrics.csv",
             "confusion": REPORTS / f"{PREFIX}_baseline_confusion.csv"}
    grid.to_csv(paths["grid"], index=False)
    pd.DataFrame(metrics).to_csv(paths["metrics"], index=False)
    pd.DataFrame(confusion).to_csv(paths["confusion"], index=False)
    common.write_manifest(
        manifest_path("baseline"), Path(__file__), HELPERS, [common.FINAL, common.INTERIM, SPLIT],
        {"version": VERSION, "stage": "baseline", "seed": SEED, "grid": GRID, "chosen": config, "bootstrap": BOOTSTRAP,
         "class_weight": "balanced", "selection": "validation macro-F1; test evaluated once"},
        [out_path, *paths.values()], {"corpus": len(final), **{p: len(d) for p, d in parts.items()},
                                       "predicted": int((out.source == "predicted").sum())})
    print(config)
    print(grid.to_string(index=False))
    print(pd.DataFrame(metrics).query("`class` == 'macro'").to_string(index=False))
    print(out.groupby("source").label_model.value_counts().unstack(fill_value=0))


def model_spec() -> dict:
    import json
    return json.loads(MODELS.read_text(encoding="utf-8"))["sentiment"]


def load_transformers():
    """Import torch/transformers with the offline model cache; the revision is pinned in ml_models.json."""
    import os
    os.environ.setdefault("HF_HOME", str(DEFAULT_HF_HOME))
    os.environ["HF_HUB_OFFLINE"] = "1"
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    return torch, AutoTokenizer, AutoModelForSequenceClassification


def class_weights(labels: pd.Series) -> list[float]:
    counts = labels.value_counts()
    return [len(labels) / (len(LABELS) * int(counts[c])) for c in LABELS]


def encode(tokenizer, texts: list[str], max_length: int):
    return tokenizer(texts, truncation=True, max_length=max_length)


def batches(enc, labels, order, size, torch, tokenizer, device):
    for start in range(0, len(order), size):
        idx = order[start:start + size]
        batch = tokenizer.pad({"input_ids": [enc["input_ids"][i] for i in idx],
                               "attention_mask": [enc["attention_mask"][i] for i in idx]}, return_tensors="pt")
        batch = {k: v.to(device) for k, v in batch.items()}
        yield batch, (None if labels is None else torch.tensor([labels[i] for i in idx], device=device))


def infer(model, tokenizer, texts: list[str], torch, device, max_length: int) -> np.ndarray:
    """Softmax probabilities in LABELS order, batched and sorted by length."""
    enc = encode(tokenizer, texts, max_length)
    order = sorted(range(len(texts)), key=lambda i: len(enc["input_ids"][i]))
    out = np.zeros((len(texts), len(LABELS)), dtype=np.float64)
    model.eval()
    with torch.no_grad():
        for start in range(0, len(order), 64):
            idx = order[start:start + 64]
            batch = tokenizer.pad({"input_ids": [enc["input_ids"][i] for i in idx],
                                   "attention_mask": [enc["attention_mask"][i] for i in idx]}, return_tensors="pt")
            with torch.autocast("cuda", dtype=torch.float16, enabled=device == "cuda"):
                logits = model(**{k: v.to(device) for k, v in batch.items()}).logits
            out[idx] = torch.softmax(logits.float(), dim=-1).cpu().numpy()
    return out


def train_run(spec: dict, train: pd.DataFrame, validation: pd.DataFrame, lr: float, seed: int, weights_path: Path) -> dict:
    """One fine-tune run; the best epoch by validation macro-F1 is saved. Test is never touched."""
    import random
    import time
    torch, tok_cls, model_cls = load_transformers()
    from transformers import get_linear_schedule_with_warmup
    cfg = FINETUNE
    random.seed(seed), np.random.seed(seed), torch.manual_seed(seed), torch.cuda.manual_seed_all(seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = tok_cls.from_pretrained(spec["id"], revision=spec["revision"])
    model = model_cls.from_pretrained(spec["id"], revision=spec["revision"], num_labels=len(LABELS)).to(device)
    enc = encode(tokenizer, train.text_model.tolist(), cfg["max_length"])
    y = [LABELS.index(label) for label in train.label]
    steps = -(-len(y) // cfg["batch_size"]) * cfg["max_epochs"]
    decay = [p for n, p in model.named_parameters() if not n.endswith("bias") and "LayerNorm" not in n]
    other = [p for n, p in model.named_parameters() if n.endswith("bias") or "LayerNorm" in n]
    optimizer = torch.optim.AdamW([{"params": decay, "weight_decay": cfg["weight_decay"]}, {"params": other, "weight_decay": 0.0}], lr=lr)
    scheduler = get_linear_schedule_with_warmup(optimizer, int(cfg["warmup_ratio"] * steps), steps)
    loss_fn = torch.nn.CrossEntropyLoss(weight=torch.tensor(class_weights(train.label), dtype=torch.float32, device=device))
    scaler = torch.amp.GradScaler("cuda", enabled=device == "cuda")
    generator = np.random.default_rng(seed)
    best, best_epoch, bad, started = -1.0, 0, 0, time.time()
    for epoch in range(1, cfg["max_epochs"] + 1):
        model.train()
        order = generator.permutation(len(y)).tolist()
        for batch, labels in batches(enc, y, order, cfg["batch_size"], torch, tokenizer, device):
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast("cuda", dtype=torch.float16, enabled=device == "cuda"):
                logits = model(**batch).logits
            loss = loss_fn(logits.float(), labels)
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(optimizer)
            scaler.update()
            scheduler.step()
        score = macro_f1(validation.label, to_labels(infer(model, tokenizer, validation.text_model.tolist(), torch, device, cfg["max_length"])))
        if score > best:
            best, best_epoch, bad = score, epoch, 0
            weights_path.parent.mkdir(parents=True, exist_ok=True)
            torch.save(model.state_dict(), weights_path)
        else:
            bad += 1
            if bad >= cfg["patience"]:
                break
    del model, optimizer
    torch.cuda.empty_cache()
    return {"learning_rate": lr, "seed": seed, "best_epoch": best_epoch, "validation_macro_f1": round(best, 4),
            "epochs_run": epoch, "seconds": round(time.time() - started)}


def weights_file(lr: float, seed: int) -> Path:
    return RUNS / f"indobertweet_lr{lr:g}_seed{seed}.pt"


def stage_finetune() -> None:
    final, labeled = load_data()
    spec = model_spec()
    parts = {p: labeled[labeled.partition == p].reset_index(drop=True) for p in ("train", "validation", "test")}
    runs = []
    for lr in FINETUNE["learning_rates"]:
        for seed in FINETUNE["seeds"]:
            run = train_run(spec, parts["train"], parts["validation"], lr, seed, weights_file(lr, seed))
            runs.append(run)
            print(run, flush=True)
    table = pd.DataFrame(runs)
    chosen_lr = float(table.groupby("learning_rate").validation_macro_f1.mean().sort_values(ascending=False, kind="stable").index[0])
    for lr, seed in ((r["learning_rate"], r["seed"]) for r in runs if r["learning_rate"] != chosen_lr):
        weights_file(lr, seed).unlink(missing_ok=True)
    torch, tok_cls, model_cls = load_transformers()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = tok_cls.from_pretrained(spec["id"], revision=spec["revision"])
    texts = final.text_model.tolist()
    seed_proba, metrics, confusion = {}, [], []
    for seed in FINETUNE["seeds"]:
        model = model_cls.from_pretrained(spec["id"], revision=spec["revision"], num_labels=len(LABELS)).to(device)
        model.load_state_dict(torch.load(weights_file(chosen_lr, seed), map_location=device))
        seed_proba[seed] = infer(model, tokenizer, texts, torch, device, FINETUNE["max_length"])
        del model
        torch.cuda.empty_cache()
    index = {u: i for i, u in enumerate(final.unit_id)}
    ensemble = np.mean([seed_proba[s] for s in FINETUNE["seeds"]], axis=0)
    members = {f"indobertweet_seed{s}": seed_proba[s] for s in FINETUNE["seeds"]} | {"indobertweet_ensemble": ensemble}
    for name, proba in members.items():
        for part, frame in parts.items():
            rows = [index[u] for u in frame.unit_id]
            pred, truth = to_labels(proba[rows]), frame.label.to_numpy()
            metrics += metric_rows(name, part, truth, pred, SEED + 4)
            confusion += confusion_rows(name, part, truth, pred)
    prob_rows = pd.concat([pd.DataFrame({"unit_id": final.unit_id, "seed": s,
                                         **{f"p_{c}": seed_proba[s][:, i].round(6) for i, c in enumerate(LABELS)}})
                           for s in FINETUNE["seeds"]])
    DATA.mkdir(parents=True, exist_ok=True)
    prob_path = DATA / "finetune_probs.csv"
    prob_rows.to_csv(prob_path, index=False)
    paths = {"runs": REPORTS / f"{PREFIX}_finetune_runs.csv", "metrics": REPORTS / f"{PREFIX}_finetune_metrics.csv",
             "confusion": REPORTS / f"{PREFIX}_finetune_confusion.csv"}
    table.to_csv(paths["runs"], index=False)
    pd.DataFrame(metrics).to_csv(paths["metrics"], index=False)
    pd.DataFrame(confusion).to_csv(paths["confusion"], index=False)
    EXPERIMENT_LOG.parent.mkdir(parents=True, exist_ok=True)
    table.assign(stage="04_sentiment_v1_finetune", model=spec["id"], selected_lr=chosen_lr).to_csv(EXPERIMENT_LOG, index=False)
    weights = [weights_file(chosen_lr, s) for s in FINETUNE["seeds"]]
    common.write_manifest(
        manifest_path("finetune"), Path(__file__), HELPERS + [MODELS], [common.FINAL, common.INTERIM, SPLIT],
        {"version": VERSION, "stage": "finetune", "seed": SEED, "finetune": FINETUNE, "model": spec, "chosen_learning_rate": chosen_lr,
         "loss": "class-weighted cross-entropy", "precision": "fp16 autocast", "torch": torch.__version__,
         "selection": "validation macro-F1 per epoch and per learning rate; test evaluated once after selection"},
        [prob_path, *paths.values(), EXPERIMENT_LOG, *weights],
        {"corpus": len(final), **{p: len(d) for p, d in parts.items()}, "runs": len(runs)})
    print(table.to_string(index=False))
    print(pd.DataFrame(metrics).query("`class` == 'macro'").to_string(index=False))


def stage_predict() -> None:
    final, labeled = load_data()
    base_metrics = pd.read_csv(REPORTS / f"{PREFIX}_baseline_metrics.csv")
    fine_metrics = pd.read_csv(REPORTS / f"{PREFIX}_finetune_metrics.csv")
    def val(frame, model):
        return float(frame[(frame.model == model) & (frame.partition == "validation") & (frame["class"] == "macro")].f1.iloc[0])
    scores = {"tfidf_logreg": val(base_metrics, "tfidf_logreg"), "indobertweet_ensemble": val(fine_metrics, "indobertweet_ensemble")}
    chosen = CHOSEN_MODEL
    if chosen == "tfidf_logreg":
        base = pd.read_csv(DATA / "baseline_predictions.csv", dtype={"unit_id": str})
        proba = base[[f"p_{c}" for c in LABELS]].to_numpy()
        inputs = [DATA / "baseline_predictions.csv"]
    else:
        probs = pd.read_csv(DATA / "finetune_probs.csv", dtype={"unit_id": str})
        mean = probs.groupby("unit_id", sort=False)[[f"p_{c}" for c in LABELS]].mean().reindex(final.unit_id)
        proba = mean.to_numpy()
        inputs = [DATA / "finetune_probs.csv"]
    annotated = labeled.set_index("unit_id").label
    is_annotated = final.unit_id.isin(annotated.index)
    out = pd.DataFrame({"unit_id": final.unit_id, "source": np.where(is_annotated, "annotated", "predicted"),
                        "label_annotated": final.unit_id.map(annotated).fillna(""), "label_model": to_labels(proba),
                        **{f"p_{c}": proba[:, i].round(6) for i, c in enumerate(LABELS)}, "max_prob": proba.max(axis=1).round(6)})
    out["label"] = np.where(is_annotated, out.label_annotated, out.label_model)
    out["model"] = chosen
    out_path = DATA / "predictions.csv"
    out.to_csv(out_path, index=False)
    summary = []
    for source, group in out.groupby("source"):
        for label, g in group.groupby("label"):
            summary.append({"source": source, "label": label, "n": len(g), "mean_max_prob": round(g.max_prob.mean(), 4),
                            "share_low_confidence": round(float((g.max_prob < LOW_CONFIDENCE).mean()), 4)})
    summary_path = REPORTS / f"{PREFIX}_predictions_summary.csv"
    pd.DataFrame(summary).to_csv(summary_path, index=False)
    common.write_manifest(manifest_path("predict"), Path(__file__), HELPERS,
                          [common.FINAL, common.INTERIM, SPLIT, *inputs, REPORTS / f"{PREFIX}_baseline_metrics.csv",
                           REPORTS / f"{PREFIX}_finetune_metrics.csv"],
                          {"version": VERSION, "stage": "predict", "validation_macro_f1": scores, "chosen_model": chosen,
                           "low_confidence_threshold": LOW_CONFIDENCE},
                          [out_path, summary_path],
                          {"corpus": len(out), "annotated": int(is_annotated.sum()), "predicted": int((~is_annotated).sum())})
    print(scores, chosen)
    print(pd.DataFrame(summary).to_string(index=False))


STAGES = {"baseline": stage_baseline, "finetune": stage_finetune, "predict": stage_predict}

if __name__ == "__main__":
    STAGES[sys.argv[1]]()
