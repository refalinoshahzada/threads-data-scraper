"""Shared helpers for the TK3 analysis scripts: hash-checked corpus loading and provenance manifests."""
from __future__ import annotations

import hashlib
import json
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw/threads_units_2026-09_v1.csv"
INTERIM = ROOT / "data/interim/threads_2026-09_pp3_flagged.csv"
FINAL = ROOT / "data/processed/threads_2026-09_pp3_final.csv"
PP3_MANIFEST = ROOT / "metadata/preprocessing_manifest_pp3.json"
FUNNEL = ROOT / "reports/funnel_pp3.csv"
STOPWORDS = ROOT / "resources/stopwords_id.txt"
KEYWORDS = ROOT / "keywords.txt"
ENGAGEMENT = ("like_count", "reply_count", "repost_count", "quote_count")
BOOL_COLUMNS = (
    "flag_text_missing", "flag_out_of_window", "flag_bot", "flag_campaign", "mentions_mbg", "flag_offtopic",
    "flag_no_words", "flag_dup_same_author", "flag_dup_text", "in_all", "in_clean", "flag_repeat_author",
    "flag_context_needed", "flag_context_root", "flag_no_context", "flag_not_relevant", "in_final",
    "audit_root_and_cue_rejected", "flag_short_text",
)


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def text_sha256_of(path: Path) -> str:
    """Hash of a text source with CRLF normalised to LF (identical on Windows and Linux checkouts)."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def load_corpus() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (all, final): all 9,368 rows with every pp3 flag, and the in_final rows (pp3 final CSV).

    Stops if the raw export, the interim file or the final file differ from the pp3 manifest.
    """
    manifest = json.loads(PP3_MANIFEST.read_text(encoding="utf-8"))
    if sha256_of(RAW) != manifest["input"]["sha256"]:
        raise ValueError("Raw export differs from the frozen snapshot")
    for path in (INTERIM, FINAL):
        if sha256_of(path) != manifest["outputs"][rel(path)]:
            raise ValueError(f"{rel(path)} differs from the pp3 manifest; rerun preprocess_v3.py")
    full = pd.read_csv(INTERIM, dtype=str, keep_default_na=False)
    for column in BOOL_COLUMNS:
        if column in full:
            full[column] = full[column].str.lower().isin(["true", "1"])
    for column in ENGAGEMENT:
        full[column + "_n"] = pd.to_numeric(full[column], errors="coerce")
    full["created"] = pd.to_datetime(full.created_at_wib, utc=True, errors="coerce").dt.tz_convert("Asia/Jakarta")
    full["date_wib"] = full.created.dt.strftime("%Y-%m-%d")
    # interim has no text_model yet: count words in the cleaned text with URLs and @mentions removed.
    masked = full.text_clean.str.replace(r"https?://\S+|www\.\S+", " ", regex=True).str.replace(r"@\w[\w.]*", " ", regex=True)
    full["n_words"] = masked.str.findall(r"[^\W\d_]+").str.len()
    final = pd.read_csv(FINAL, dtype=str, keep_default_na=False)
    if final.unit_id.tolist() != full.loc[full.in_final, "unit_id"].tolist():
        raise ValueError("Final CSV does not equal the in_final rows of the interim file")
    return full, final


def git_state() -> dict:
    def run(*args: str) -> str | None:
        try:
            return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return None
    return {"commit": run("rev-parse", "HEAD"), "dirty": bool(run("status", "--porcelain"))}


def write_manifest(path: Path, script: Path, helpers: list[Path], inputs: list[Path], parameters: dict,
                   outputs: list[Path], counts: dict) -> None:
    """Provenance manifest in the same shape as the preprocessing manifests (verified by scripts/verify_manifest.py)."""
    manifest = {
        "pipeline": {"script": script.name, "path": rel(script), "script_sha256": text_sha256_of(script),
                     "helpers": {rel(h): text_sha256_of(h) for h in helpers}, "git": git_state()},
        "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "inputs": {rel(p): sha256_of(p) for p in inputs},
        "parameters": parameters,
        "software": {"python": platform.python_version(), "pandas": pd.__version__},
        "counts": counts,
        "outputs": {rel(p): sha256_of(p) for p in outputs},
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
