"""Fine-tune IndoBERT and compare it with the published TK3 IndoBERTweet ensemble."""
from __future__ import annotations

import importlib
import json
import os
from pathlib import Path

sentiment = importlib.import_module("04_sentiment_v1")
np, pd = sentiment.np, sentiment.pd
common = sentiment.common
ROOT = common.ROOT
PREFIX = "tk3_04_sentiment_indobert_comparison_v1"
RUNS = ROOT / "runs" / PREFIX
MODEL = {
    "id": "indolem/indobert-base-uncased",
    "revision": "7ccb3cd0f5b08ffbaa465aade22328e8600e23eb",
    "weights_sha256": "f8b5cef307af1f6953a241c7d993104418321ca56f7155681b0656f7a2bc62c3",
}
PARTITIONS = ("train", "validation", "test")


def checked_csv(path: Path, expected_hash: str) -> pd.DataFrame:
    """Read an input only when it matches the original experiment."""
    if not path.is_file():
        raise SystemExit(f"Missing {common.rel(path)}. Use the original TK3 input (see docs/tk3_sentiment_comparison.md).")
    if common.sha256_of(path) != expected_hash:
        raise SystemExit(f"SHA-256 mismatch for {common.rel(path)}. Use the original TK3 bytes.")
    return pd.read_csv(path, dtype={"unit_id": str}, keep_default_na=False)


def run() -> None:
    """Match the original training budget and evaluate on the same held-out units."""
    original_path = sentiment.manifest_path("finetune")
    original = json.loads(original_path.read_text(encoding="utf-8"))
    config = sentiment.FINETUNE
    if json.dumps(config, sort_keys=True) != json.dumps(original["parameters"]["finetune"], sort_keys=True):
        raise SystemExit("Training settings differ from the published IndoBERTweet experiment.")

    final_path, split_path = common.FINAL, sentiment.SPLIT
    split = checked_csv(split_path, original["inputs"][common.rel(split_path)])
    final = checked_csv(final_path, original["inputs"][common.rel(final_path)])
    labeled = split.merge(final[["unit_id", "text_model"]], on="unit_id", validate="one_to_one")
    if len(labeled) != len(split):
        raise SystemExit("Some annotated units are missing from the final corpus.")
    parts = {p: labeled.loc[labeled.partition.eq(p)].reset_index(drop=True) for p in PARTITIONS}
    if any(len(parts[p]) != original["counts"][p] for p in PARTITIONS):
        raise SystemExit("Partition sizes differ from the published experiment.")

    original_metrics_path = sentiment.REPORTS / f"{sentiment.PREFIX}_finetune_metrics.csv"
    original_confusion_path = sentiment.REPORTS / f"{sentiment.PREFIX}_finetune_confusion.csv"
    original_metrics = checked_csv(original_metrics_path, original["outputs"][common.rel(original_metrics_path)])
    original_confusion = checked_csv(original_confusion_path, original["outputs"][common.rel(original_confusion_path)])

    os.environ.setdefault("HF_HOME", str(Path.home() / ".cache" / "huggingface"))
    torch, tokenizer_class, model_class = sentiment.load_transformers()
    from huggingface_hub import hf_hub_download
    import transformers

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Training IndoBERT on {device}.", flush=True)
    checkpoint = Path(hf_hub_download(MODEL["id"], "pytorch_model.bin", revision=MODEL["revision"], local_files_only=True))
    if common.sha256_of(checkpoint) != MODEL["weights_sha256"]:
        raise SystemExit("IndoBERT checkpoint hash does not match the pinned release.")

    runs, weights = [], {}
    for lr in config["learning_rates"]:
        for seed in config["seeds"]:
            weights[lr, seed] = RUNS / f"indobert_lr{lr:g}_seed{seed}.pt"
            result = sentiment.train_run(MODEL, parts["train"], parts["validation"], lr, seed, weights[lr, seed])
            runs.append(result)
            print(result, flush=True)
    run_table = pd.DataFrame(runs)
    scores = run_table.groupby("learning_rate").validation_macro_f1.mean()
    chosen_lr = float(scores.sort_values(ascending=False, kind="stable").index[0])

    tokenizer = tokenizer_class.from_pretrained(MODEL["id"], revision=MODEL["revision"])
    texts = labeled.text_model.tolist()
    probabilities = []
    for seed in config["seeds"]:
        model = model_class.from_pretrained(MODEL["id"], revision=MODEL["revision"], num_labels=len(sentiment.LABELS))
        state = torch.load(weights[chosen_lr, seed], map_location="cpu", weights_only=True)
        model.load_state_dict(state)
        del state
        model.to(device)
        probabilities.append(sentiment.infer(model, tokenizer, texts, torch, device, config["max_length"]))
        del model
        torch.cuda.empty_cache()
    predictions = sentiment.to_labels(np.mean(probabilities, axis=0))

    metrics, confusion = [], []
    for partition in PARTITIONS:
        mask = labeled.partition.eq(partition).to_numpy()
        truth, pred = labeled.label.to_numpy()[mask], predictions[mask]
        metrics.extend(sentiment.metric_rows("indobert_ensemble", partition, truth, pred, sentiment.SEED + 4))
        confusion.extend(sentiment.confusion_rows("indobert_ensemble", partition, truth, pred))
    tables = {
        "runs": run_table,
        "metrics": pd.concat([original_metrics.loc[original_metrics.model.eq(sentiment.MODEL_NAME)], pd.DataFrame(metrics)]),
        "confusion": pd.concat([original_confusion.loc[original_confusion.model.eq(sentiment.MODEL_NAME)], pd.DataFrame(confusion)]),
    }
    outputs = []
    for name, table in tables.items():
        path = sentiment.REPORTS / f"{PREFIX}_{name}.csv"
        table.to_csv(path, index=False)
        outputs.append(path)
    kept_weights = [weights[chosen_lr, seed] for seed in config["seeds"]]
    common.write_manifest(
        ROOT / f"metadata/analysis_{PREFIX.removeprefix('tk3_')}_manifest.json",
        Path(__file__), [Path(sentiment.__file__), Path(common.__file__)],
        [original_path, final_path, split_path, original_metrics_path, original_confusion_path],
        {"model": MODEL, "finetune": config, "chosen_learning_rate": chosen_lr,
         "selection": original["parameters"]["selection"], "device": device,
         "precision": "fp16 autocast" if device == "cuda" else "fp32",
         "torch": torch.__version__, "transformers": transformers.__version__},
        [*outputs, *kept_weights], {**{p: len(parts[p]) for p in PARTITIONS}, "runs": len(runs)},
    )
    for (lr, _), path in weights.items():
        if lr != chosen_lr:
            path.unlink()
    print(tables["metrics"].loc[lambda table: table["class"].eq("macro")].to_string(index=False))


if __name__ == "__main__":
    run()
