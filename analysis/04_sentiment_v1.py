"""TK3 stage 04: IndoBERTweet sentiment model fine-tuned on the annotated 25%, applied to the other 75%.

Run: python analysis/04_sentiment_v1.py <stage>
  finetune   fine-tune IndoBERTweet: learning rate x 3 seeds, best epoch by validation macro-F1, weights in runs/;
             the three seeds of the best learning rate form the ensemble (probabilities averaged); metrics on
             train/validation/test (test is only evaluated, never used for any choice)
  predict    label all 3,413 units: annotated units keep their annotation, the others get the ensemble label

Run finetune with the cache of the pinned model (HF_HOME, see analysis/ml_models.json); the CUDA packages are in
requirements-analysis.txt. GPU training is not bit-reproducible; what is reproduced exactly is predict from the
saved per-seed probabilities, and the weights are hashed in the manifest.

Labels are AI annotations (stage 03), never human ground truth. Per-unit outputs stay under data/analysis/;
reports contain aggregates only.
"""
from __future__ import annotations

import sys
from pathlib import Path

try:
    import torch  # noqa: F401
except (ImportError, OSError):
    pass

import numpy as np
import pandas as pd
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
HELPERS = [Path(common.__file__)]
MODELS = ROOT / "analysis/ml_models.json"
RUNS = ROOT / "runs/tk3_04_sentiment_v1"
FINETUNE = {"learning_rates": (2e-5, 3e-5, 5e-5), "seeds": (SEED, SEED + 1, SEED + 2), "batch_size": 16,
            "max_epochs": 5, "patience": 2, "warmup_ratio": 0.1, "weight_decay": 0.01, "max_length": 128}
DEFAULT_HF_HOME = Path("D:/# Download/tk3_ml/hf_home")
LOW_CONFIDENCE = 0.6
MODEL_NAME = "indobertweet_ensemble"


def manifest_path(stage: str) -> Path:
    """Manifest path of a stage."""
    return ROOT / f"metadata/analysis_04_sentiment_v1_{stage}_manifest.json"


def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (final corpus with text_model, labeled rows with partition)."""
    _, final = common.load_corpus()
    split = pd.read_csv(SPLIT, dtype=str, keep_default_na=False)
    labeled = split.merge(final[["unit_id", "unit_type", "text_model"]], on="unit_id", validate="one_to_one")
    return final, labeled


def to_labels(proba: np.ndarray) -> np.ndarray:
    """Most probable label per row."""
    return np.array(LABELS)[proba.argmax(axis=1)]


def macro_f1(y_true, y_pred) -> float:
    """Macro-averaged F1 over the three classes."""
    return float(f1_score(y_true, y_pred, labels=list(LABELS), average="macro", zero_division=0))


def bootstrap_ci(y_true: np.ndarray, y_pred: np.ndarray, seed: int) -> tuple[float, float]:
    """95% bootstrap interval of macro-F1."""
    rng = np.random.default_rng(seed)
    n = len(y_true)
    scores = [macro_f1(y_true[i], y_pred[i]) for i in (rng.integers(0, n, n) for _ in range(BOOTSTRAP))]
    low, high = np.percentile(scores, [2.5, 97.5])
    return round(float(low), 4), round(float(high), 4)


def metric_rows(name: str, part: str, y_true: np.ndarray, y_pred: np.ndarray, seed: int) -> list[dict]:
    """Per-class and macro precision, recall and F1."""
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=list(LABELS), zero_division=0)
    rows = [{"model": name, "partition": part, "class": c, "precision": round(p[i], 4), "recall": round(r[i], 4),
             "f1": round(f[i], 4), "support": int(s[i])} for i, c in enumerate(LABELS)]
    low, high = bootstrap_ci(y_true, y_pred, seed)
    rows.append({"model": name, "partition": part, "class": "macro", "precision": round(float(p.mean()), 4),
                 "recall": round(float(r.mean()), 4), "f1": round(macro_f1(y_true, y_pred), 4), "support": int(s.sum()),
                 "f1_ci_low": low, "f1_ci_high": high})
    return rows


def confusion_rows(name: str, part: str, y_true: np.ndarray, y_pred: np.ndarray) -> list[dict]:
    """Confusion matrix as table rows."""
    matrix = confusion_matrix(y_true, y_pred, labels=list(LABELS))
    return [{"model": name, "partition": part, "true": t, **{f"pred_{c}": int(matrix[i, j]) for j, c in enumerate(LABELS)}}
            for i, t in enumerate(LABELS)]


def model_spec() -> dict:
    """Pinned model id and revision from ml_models.json."""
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
    """Inverse-frequency class weights for the loss."""
    counts = labels.value_counts()
    return [len(labels) / (len(LABELS) * int(counts[c])) for c in LABELS]


def encode(tokenizer, texts: list[str], max_length: int):
    """Tokenize texts with truncation."""
    return tokenizer(texts, truncation=True, max_length=max_length)


def batches(enc, labels, order, size, torch, tokenizer, device):
    """Yield padded batches in the given order."""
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
    """Weights path of one fine-tune run."""
    return RUNS / f"indobertweet_lr{lr:g}_seed{seed}.pt"


def stage_finetune() -> None:
    """Fine-tune every learning rate and seed, then evaluate and save the chosen ensemble."""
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
    members = {f"indobertweet_seed{s}": seed_proba[s] for s in FINETUNE["seeds"]} | {MODEL_NAME: ensemble}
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
    weights = [weights_file(chosen_lr, s) for s in FINETUNE["seeds"]]
    common.write_manifest(
        manifest_path("finetune"), Path(__file__), HELPERS + [MODELS], [common.FINAL, common.INTERIM, SPLIT],
        {"version": VERSION, "stage": "finetune", "seed": SEED, "finetune": FINETUNE, "model": spec, "chosen_learning_rate": chosen_lr,
         "loss": "class-weighted cross-entropy", "precision": "fp16 autocast", "torch": torch.__version__,
         "selection": "validation macro-F1 per epoch and per learning rate; test evaluated once after selection"},
        [prob_path, *paths.values(), *weights],
        {"corpus": len(final), **{p: len(d) for p, d in parts.items()}, "runs": len(runs)})
    print(table.to_string(index=False))
    print(pd.DataFrame(metrics).query("`class` == 'macro'").to_string(index=False))


def stage_predict() -> None:
    """Label all units: annotation where available, ensemble prediction otherwise."""
    final, labeled = load_data()
    probs_path = DATA / "finetune_probs.csv"
    probs = pd.read_csv(probs_path, dtype={"unit_id": str})
    proba = probs.groupby("unit_id", sort=False)[[f"p_{c}" for c in LABELS]].mean().reindex(final.unit_id).to_numpy()
    annotated = labeled.set_index("unit_id").label
    is_annotated = final.unit_id.isin(annotated.index)
    out = pd.DataFrame({"unit_id": final.unit_id, "source": np.where(is_annotated, "annotated", "predicted"),
                        "label_annotated": final.unit_id.map(annotated).fillna(""), "label_model": to_labels(proba),
                        **{f"p_{c}": proba[:, i].round(6) for i, c in enumerate(LABELS)}, "max_prob": proba.max(axis=1).round(6)})
    out["label"] = np.where(is_annotated, out.label_annotated, out.label_model)
    out["model"] = MODEL_NAME
    out_path = DATA / "predictions.csv"
    out.to_csv(out_path, index=False)
    summary = []
    for source, group in out.groupby("source"):
        for label, g in group.groupby("label"):
            summary.append({"source": source, "label": label, "n": len(g), "mean_max_prob": round(g.max_prob.mean(), 4),
                            "share_low_confidence": round(float((g.max_prob < LOW_CONFIDENCE).mean()), 4)})
    summary_path = REPORTS / f"{PREFIX}_predictions_summary.csv"
    pd.DataFrame(summary).to_csv(summary_path, index=False)
    common.write_manifest(manifest_path("predict"), Path(__file__), HELPERS, [common.FINAL, common.INTERIM, SPLIT, probs_path],
                          {"version": VERSION, "stage": "predict", "model": MODEL_NAME, "low_confidence_threshold": LOW_CONFIDENCE},
                          [out_path, summary_path],
                          {"corpus": len(out), "annotated": int(is_annotated.sum()), "predicted": int((~is_annotated).sum())})
    print(pd.DataFrame(summary).to_string(index=False))


STAGES = {"finetune": stage_finetune, "predict": stage_predict}

if __name__ == "__main__":
    if sys.argv[1:2] not in (["finetune"], ["predict"]):
        sys.exit(__doc__)
    STAGES[sys.argv[1]]()
