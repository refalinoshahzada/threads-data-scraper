"""Iteration 3 of the Threads MBG 2027 preprocessing: one analysis corpus for TK3.

Run: python preprocessing/preprocess_v3.py

Changes from preprocess_v2.py, found by auditing the v2 output (in_clean 6,762):
  1. Relevance is decided per unit: a unit is relevant when ITS OWN text names MBG/BGN (relevance_basis =
     own_mention). Replies that are relevant only through their thread are not part of the analysis corpus
     (2,005 + 1,344 units); they stay in the interim file with flag_not_relevant.
     Evidence (reading audit, 60 units per stratum, two raters, scripts/audit_relevance_pp3.py): the units
     the earlier "reply with root MBG + budget/programme cue word" rule would have kept were judged to
     discuss the budget allocation in only 3% (own text) / 12% (with context) of cases, and replies
     relevant only via the thread in 0%; own-mention units in 53%. REPLY_CUE_PATTERN is kept only to
     reproduce that audit stratum; it is not used to select units.
  2. in_final = in_clean AND own mention. data/processed holds ONLY in_final rows (the one corpus used for
     TK3); data/interim keeps all rows with every flag, so nothing is lost and every exclusion is counted
     in the funnel.
  3. flag_short_text marks units with fewer than MIN_WORDS words (kept for sentiment; topic models may
     skip them).
Raw (data/raw, never modified) -> flags -> data/interim -> model text -> data/processed (one final CSV).
Quality problems are flagged, not silently dropped. No train/test split here: split by thread_root_id
at modeling time.
"""
from __future__ import annotations

import csv
import hashlib
import json
import platform
import re
import subprocess
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import emoji
import pandas as pd

# ---- Parameters: edit here, then re-run. The functions below contain no dataset-specific values.
PIPELINE_VERSION = "3.0"
DATASET_VERSION = "2026-09_v1"
ROOT = Path(__file__).resolve().parent.parent
INPUT_CSV = ROOT / f"data/raw/threads_units_{DATASET_VERSION}.csv"
EXPECTED_INPUT_SHA256 = "95c2af37f13bbacbebff1a04c7ac311c6e972e2c5cb67ce64b85e3d882d728df"
INTERIM_DIR = ROOT / "data/interim"
PROCESSED_DIR = ROOT / "data/processed"
REPORT_DIR = ROOT / "reports"
MANIFEST_PATH = ROOT / "metadata/preprocessing_manifest_pp3.json"
INTERIM_FILE = INTERIM_DIR / "threads_2026-09_pp3_flagged.csv"
FINAL_CSV = PROCESSED_DIR / "threads_2026-09_pp3_final.csv"
AUDIT_FILE = INTERIM_DIR / "threads_2026-09_pp3_relevance_audit_sample.csv"  # private: contains text
START_WIB = pd.Timestamp("2026-09-03T00:00:00+07:00")
END_WIB = pd.Timestamp("2026-09-30T23:59:59+07:00")
# Meta AI (@meta.ai): 818 automatic replies; identity checked on 3 public permalinks (28 Oct 2026).
BOT_AUTHOR_HASH = "80ac16d6a37404aab983670ed2377d29d47475f8f68e3b6036b379ede67eb0c7"
CAMPAIGN_HASHTAGS = ("#jagaindonesia", "#gizidanpendidikan")
# An account with at least REPEAT_MIN_COPIES units whose word sets overlap (Jaccard) >= REPEAT_JACCARD
# with an earlier unit of the same account is treated as repetitive. 0.4 / 10 isolates one account.
REPEAT_JACCARD = 0.4
REPEAT_MIN_COPIES = 10
# AUDIT ONLY: the rejected v3-prototype rule (reply, root names MBG, reply has one of these cue words).
# It defines the audit stratum root_and_cue_rejected; it is NOT used to select units.
REPLY_CUE_PATTERN = re.compile(
    r"\b(?:anggar|dana|duit|uang|triliun|miliar|apbn|apbd|pajak|biaya|budget|utang|hutang|defisit|efisien"
    r"|subsidi|bpjs|makan|gizi|susu|menu|dapur|keracun|siswa|sekolah|murid|anak|guru|pendidik|program"
    r"|pemerintah|prabowo|presiden|menkeu|purbaya|dpr|negara|rakyat|korup|rp)\w*|\b\d+\s*t\b", re.I)
MIN_WORDS = 5          # fewer words than this -> flag_short_text
AUDIT_PER_STRATUM = 60  # reading-audit sample size per relevance stratum
AUDIT_SEED = 42
URL_TOKEN = "HTTPURL"   # IndoBERTweet training format
USER_TOKEN = "@USER"    # IndoBERTweet training format

MBG_PATTERN = re.compile(
    r"\b(mbg|kmbg|bgn|sppg)\b|makan\s+bergizi|makan\s+siang\s+gratis|badan\s+gizi", re.I)
# "MBG 2027" also appears in unrelated Malaysian posts (driving license, vespa, emcee); 5 units found.
OFFTOPIC_PATTERN = re.compile(r"vespa|jentera|\blesen\b|emcee|@mbgvlj", re.I)
URL_PATTERN = re.compile(r"https?://\S+|www\.\S+", re.I)
MENTION_PATTERN = re.compile(r"(?<!\w)@\w(?:[\w.]*\w)?")
REQUIRED = (
    "platform", "unit_id", "unit_type", "parent_id", "root_id", "text",
    "created_at_utc", "created_at_wib", "like_count", "reply_count", "repost_count",
    "quote_count", "permalink", "author_hash", "matched_keywords", "search_mode",
    "scraped_at_utc",
)
# Only columns that vary inside in_final: context_model / flag_context_needed / relevance_basis are constant
# there (every unit names MBG itself) and live in data/interim.
ANALYSIS_COLUMNS = (
    "unit_id", "unit_type", "parent_id", "thread_root_id", "created_at_wib", "author_hash",
    "like_count", "reply_count", "repost_count", "quote_count",
    "text_model", "flag_short_text",
)


def step1_load_validate(path: Path = INPUT_CSV) -> pd.DataFrame:
    """Check the frozen input, read IDs as strings, keep the source text untouched in text_raw."""
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != EXPECTED_INPUT_SHA256:
        raise ValueError(f"Input SHA-256 differs from frozen snapshot: {actual}")
    df = pd.read_csv(path, dtype={"unit_id": str, "parent_id": str, "root_id": str,
                                  "author_hash": str, "text": str})
    missing = set(REQUIRED) - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if df.unit_id.isna().any() or df.unit_id.duplicated().any():
        raise ValueError("unit_id must be present and unique")
    for column in ("unit_id", "parent_id", "root_id"):
        if not df[column].dropna().str.fullmatch(r"[0-9]+").all():
            raise ValueError(f"{column} must remain a digit-only string")
    times = pd.to_datetime(df.created_at_wib, utc=True, errors="coerce")
    if times.isna().any():
        raise ValueError("Invalid created_at_wib timestamp")
    df["created_at"] = times.dt.tz_convert("Asia/Jakarta")
    df["text_raw"] = df.text.copy()
    return df


def clean_characters(value: str | None) -> str:
    """Repair Unicode and whitespace only; words, case, hashtags, and emoji stay as written."""
    if value is None or pd.isna(value):
        return ""
    text = unicodedata.normalize("NFKC", str(value))
    text = text.replace("\u200b", "").replace("\u200c", "").replace("\ufeff", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def step2_clean_and_flag(df: pd.DataFrame) -> pd.DataFrame:
    """Light character cleaning plus the row-level quality flags (missing, no words, off-topic, window, bot, campaign)."""
    df = df.copy()
    df["text_clean"] = df.text_raw.map(clean_characters)
    df["flag_text_missing"] = df.text_clean.eq("")
    df["flag_out_of_window"] = ~df.created_at.between(START_WIB, END_WIB)
    df["flag_bot"] = df.author_hash.eq(BOT_AUTHOR_HASH)
    signature = re.compile("|".join(re.escape(tag) + r"\b" for tag in CAMPAIGN_HASHTAGS), re.I)
    df["flag_campaign"] = df.text_clean.map(lambda s: bool(signature.search(s)))
    df["mentions_mbg"] = df.text_clean.map(lambda s: bool(MBG_PATTERN.search(s)))
    df["flag_offtopic"] = df.text_clean.map(lambda s: bool(OFFTOPIC_PATTERN.search(s)))
    # Nothing but URL/mention tokens or symbols left (emoji count as words: they carry sentiment).
    stripped = df.text_clean.map(model_text).str.replace(URL_TOKEN, "").str.replace(USER_TOKEN, "")
    df["flag_no_words"] = ~df.flag_text_missing & ~stripped.str.contains(r"[^\W\d_]", regex=True)
    return df


def step3_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """Flag repeated text. Identical text is kept once (non-flagged, then earliest) before any train/test split."""
    df = df.copy()
    eligible = ~(df.flag_text_missing | df.flag_no_words | df.flag_offtopic | df.flag_out_of_window)
    # Identical = identical model input (case, URLs, and mentions masked), so no near-copy can leak across a later split.
    df["dup_key"] = df.text_clean.map(model_text)
    pool = df[eligible].assign(_flagged=df.flag_bot | df.flag_campaign)
    chronological = pool.sort_values(["created_at", "unit_id"], kind="stable")
    same_author = chronological.duplicated(["author_hash", "dup_key"])
    keep_order = pool.sort_values(["_flagged", "created_at", "unit_id"], kind="stable")
    extra_copy = keep_order.duplicated("dup_key")
    df["flag_dup_same_author"] = same_author.reindex(df.index, fill_value=False)
    df["flag_dup_text"] = extra_copy.reindex(df.index, fill_value=False)
    df["dup_group_size"] = (pool.groupby("dup_key").unit_id.transform("size")
                            .reindex(df.index).fillna(0).astype(int))
    df["in_all"] = eligible & ~df.flag_dup_text
    df["in_clean"] = df.in_all & ~df.flag_bot & ~df.flag_campaign
    return df


def step3b_repeat_author(df: pd.DataFrame) -> pd.DataFrame:
    """Flag accounts that post many near-copies of their own text; they stay in in_all, not in_clean."""
    df = df.copy()
    words = df.dup_key.map(lambda t: frozenset(re.findall(r"\w+", t)))
    pool = df[df.in_all & ~df.flag_bot & ~df.flag_campaign].sort_values(["created_at", "unit_id"])
    repeat_authors = set()
    for author, group in pool.groupby("author_hash"):
        if len(group) < REPEAT_MIN_COPIES:
            continue
        kept, copies = [], 0
        for w in words[group.index]:
            if w and any(len(w & k) / len(w | k) >= REPEAT_JACCARD for k in kept):
                copies += 1
            else:
                kept.append(w)
        if copies >= REPEAT_MIN_COPIES:
            repeat_authors.add(author)
    df["flag_repeat_author"] = df.author_hash.isin(repeat_authors) & ~df.flag_bot & ~df.flag_campaign
    df["in_clean"] = df.in_all & ~df.flag_bot & ~df.flag_campaign & ~df.flag_repeat_author
    return df


def step4_thread_context(df: pd.DataFrame) -> pd.DataFrame:
    """Find the thread root; replies without MBG get the parent text (plus root text if the parent lacks MBG)."""
    df = df.copy()
    parent_of = dict(zip(df.unit_id, df.parent_id))
    known = set(parent_of)

    def root(row: pd.Series) -> str | None:
        if pd.notna(row.root_id):
            return row.root_id
        current, seen = row.unit_id, set()
        for _ in range(50):
            if current in seen:
                return None
            seen.add(current)
            if current not in known:
                return current
            parent = parent_of[current]
            if pd.isna(parent):
                return current
            current = parent
        return None

    df["thread_root_id"] = df.apply(root, axis=1)
    reply = df.unit_type.ne("post")
    df["flag_context_needed"] = reply & ~df.mentions_mbg
    text_of = dict(zip(df.unit_id, df.text_clean))
    mbg_of = dict(zip(df.unit_id, df.mentions_mbg))
    parent_text = df.parent_id.map(text_of).fillna("")
    root_text = df.thread_root_id.map(text_of).fillna("")
    parent_mbg = df.parent_id.map(mbg_of).eq(True)
    root_mbg = df.thread_root_id.map(mbg_of).eq(True)
    add_root = df.flag_context_needed & ~parent_mbg & root_mbg & df.thread_root_id.ne(df.parent_id)
    context = parent_text.where(~add_root, (root_text + " " + parent_text).str.strip())
    df["flag_context_root"] = add_root
    df["context_text"] = context.where(df.flag_context_needed, "")
    df["flag_no_context"] = df.flag_context_needed & df.context_text.eq("")
    return df


def step4b_relevance(df: pd.DataFrame) -> pd.DataFrame:
    """Relevant = the unit's own text names MBG/BGN (and it is not off-topic). Build in_final."""
    df = df.copy()
    root_off = df.thread_root_id.map(dict(zip(df.unit_id, df.flag_offtopic))).eq(True)
    relevant = df.mentions_mbg & ~df.flag_offtopic & ~root_off
    df["relevance_basis"] = "none"
    df.loc[relevant, "relevance_basis"] = "own_mention"
    df["flag_not_relevant"] = ~relevant
    df["in_final"] = df.in_clean & relevant
    # Units the rejected prototype rule would have kept (audit stratum only).
    reply = df.unit_type.ne("post")
    cue = df.text_clean.map(lambda s: bool(REPLY_CUE_PATTERN.search(s)))
    root_mbg = df.thread_root_id.map(dict(zip(df.unit_id, df.mentions_mbg))).eq(True)
    df["audit_root_and_cue_rejected"] = reply & ~df.mentions_mbg & root_mbg & cue & ~df.flag_offtopic & ~root_off
    return df


def model_text(text: str) -> str:
    """IndoBERTweet input: lowercase, @USER / HTTPURL tokens, emoji as text; negation and words kept."""
    if not text:
        return ""
    text = URL_PATTERN.sub(f" {URL_TOKEN} ", text.lower())
    text = MENTION_PATTERN.sub(f" {USER_TOKEN} ", text)
    text = emoji.demojize(text)
    return re.sub(r"\s+", " ", text).strip()


def step5_model_text(df: pd.DataFrame) -> pd.DataFrame:
    """Add the minimal model-ready text and its optional parent context (tokenizer text pair)."""
    df = df.copy()
    df["text_model"] = df.text_clean.map(model_text)
    df["context_model"] = df.context_text.map(model_text)
    words = df.text_model.str.replace(URL_TOKEN, " ").str.replace(USER_TOKEN, " ").str.findall(r"[^\W\d_]+")
    df["flag_short_text"] = words.str.len().lt(MIN_WORDS)  # emoji words count: they carry sentiment
    return df


def step6_write_reports(df: pd.DataFrame) -> dict:
    """Write aggregate funnel, flag summary, and the list of replies whose text must be re-checked."""
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    active = pd.Series(True, index=df.index)
    funnel = []
    for step, excluded in (
        ("input", pd.Series(False, index=df.index)),
        ("missing text", df.flag_text_missing),
        ("no words after masking", df.flag_no_words),
        ("off-topic MBG 2027", df.flag_offtopic),
        ("out of window", df.flag_out_of_window),
        ("identical text (keep one)", df.flag_dup_text),
        ("bot account", df.flag_bot),
        ("campaign hashtag", df.flag_campaign),
        ("repetitive account", df.flag_repeat_author),
        ("not relevant (own text does not name MBG)", df.flag_not_relevant),
    ):
        n_before = int(active.sum())
        removed = int((active & excluded).sum())
        active &= ~excluded
        funnel.append((step, n_before, removed, int(active.sum())))
        if step == "identical text (keep one)":
            funnel.append(("-> in_all (analysis with flagged data)", int(active.sum()), 0, int(active.sum())))
    funnel.append(("-> in_final (TK3 analysis corpus)", int(active.sum()), 0, int(active.sum())))
    pd.DataFrame(funnel, columns=["step", "n_in", "n_flagged", "n_out"]).to_csv(
        REPORT_DIR / "funnel_pp3.csv", index=False, encoding="utf-8")

    last_day = df.created_at.dt.date.eq(pd.Timestamp("2026-09-30").date())
    flags = {
        "units": len(df),
        "flag_text_missing": int(df.flag_text_missing.sum()),
        "flag_no_words": int(df.flag_no_words.sum()),
        "flag_offtopic": int(df.flag_offtopic.sum()),
        "flag_out_of_window": int(df.flag_out_of_window.sum()),
        "flag_bot": int(df.flag_bot.sum()),
        "flag_campaign": int(df.flag_campaign.sum()),
        "flag_repeat_author": int(df.flag_repeat_author.sum()),
        "flag_context_root": int(df.flag_context_root.sum()),
        "flag_campaign_authors": int(df[df.flag_campaign].author_hash.nunique()),
        "flag_campaign_on_30_sep": int((df.flag_campaign & last_day).sum()),
        "rows_in_identical_text_groups": int((df.dup_group_size > 1).sum()),
        "flag_dup_text_extra_copies": int(df.flag_dup_text.sum()),
        "flag_dup_same_author": int(df.flag_dup_same_author.sum()),
        "max_same_text_by_one_author": int(df[~df.flag_text_missing]
                                           .groupby(["author_hash", "dup_key"]).size().max()),
        "reply_crawl_units": int(df.search_mode.eq("reply_crawl").sum()),
        "reply_crawl_without_mbg": int((df.search_mode.eq("reply_crawl") & ~df.mentions_mbg).sum()),
        "flag_context_needed": int(df.flag_context_needed.sum()),
        "flag_no_context": int(df.flag_no_context.sum()),
        "not_relevant_among_in_clean": int((df.in_clean & df.flag_not_relevant).sum()),
        "in_clean_own_mention": int((df.in_clean & df.relevance_basis.eq("own_mention")).sum()),
        "in_clean_root_and_cue_rejected": int((df.in_clean & df.audit_root_and_cue_rejected).sum()),
        "short_text_in_final": int((df.in_final & df.flag_short_text).sum()),
        "in_all": int(df.in_all.sum()),
        "in_clean": int(df.in_clean.sum()),
        "in_final": int(df.in_final.sum()),
    }
    pd.DataFrame(sorted(flags.items()), columns=["metric", "value"]).to_csv(
        REPORT_DIR / "flag_summary_pp3.csv", index=False, encoding="utf-8")

    check = df[df.flag_text_missing][["unit_id", "unit_type", "search_mode", "permalink",
                                      "like_count", "reply_count"]].copy()
    check["decision"] = ""  # image_only -> drop; fetch_failed -> re-collect
    check.to_csv(REPORT_DIR / "missing_text_check_pp3.csv", index=False, encoding="utf-8")
    return flags


def step6b_audit_sample(df: pd.DataFrame) -> None:
    """Seeded reading-audit sample per stratum (private file with text; used to validate the relevance rule)."""
    strata = {
        "own_mention": df.in_clean & df.relevance_basis.eq("own_mention"),
        "root_and_cue": df.in_clean & df.audit_root_and_cue_rejected,
        "context_only_excluded": df.in_clean & df.flag_not_relevant & ~df.audit_root_and_cue_rejected,
    }
    parts = []
    for name, mask in strata.items():
        pick = df[mask].sample(n=min(AUDIT_PER_STRATUM, int(mask.sum())), random_state=AUDIT_SEED)
        parts.append(pick.assign(stratum=name))
    sample = pd.concat(parts)[["unit_id", "stratum", "unit_type", "text_clean", "context_text"]]
    sample.to_csv(AUDIT_FILE, index=False, encoding="utf-8", quoting=csv.QUOTE_ALL)


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_state() -> dict:
    def run(*args: str) -> str | None:
        try:
            return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                                  check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return None
    return {"commit": run("rev-parse", "HEAD"), "dirty": bool(run("status", "--porcelain"))}


def step7_write_outputs(df: pd.DataFrame, flags: dict) -> None:
    """Write processed files and a provenance manifest (inputs, parameters, versions, outputs)."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df.loc[df.in_final, list(ANALYSIS_COLUMNS)].to_csv(
        FINAL_CSV, index=False, encoding="utf-8", quoting=csv.QUOTE_ALL)
    manifest = {
        "pipeline": {"script": Path(__file__).name, "version": PIPELINE_VERSION,
                     "script_sha256": sha256_of(Path(__file__)), "git": git_state()},
        "dataset_version": DATASET_VERSION,
        "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "input": {"file": INPUT_CSV.name, "sha256": EXPECTED_INPUT_SHA256},
        "parameters": {
            "window_wib": [START_WIB.isoformat(), END_WIB.isoformat()],
            "campaign_hashtags": list(CAMPAIGN_HASHTAGS),
            "repeat_author": {"jaccard": REPEAT_JACCARD, "min_copies": REPEAT_MIN_COPIES}, "bot_author_hash": BOT_AUTHOR_HASH,
            "model_tokens": {"url": URL_TOKEN, "user": USER_TOKEN},
            "relevance": {"reply_cue_pattern": REPLY_CUE_PATTERN.pattern, "min_words": MIN_WORDS,
                          "rule": "own_mention_only", "audit_only_reply_cue_pattern": REPLY_CUE_PATTERN.pattern,
                          "audit_per_stratum": AUDIT_PER_STRATUM, "audit_seed": AUDIT_SEED},
            "target_model": "indolem/indobertweet-base-uncased",
        },
        "software": {"python": platform.python_version(), "pandas": pd.__version__,
                     "emoji": emoji.__version__},
        "counts": flags,
        "outputs": {p.relative_to(ROOT).as_posix(): sha256_of(p)
                    for p in (INTERIM_FILE, FINAL_CSV, AUDIT_FILE,
                              REPORT_DIR / "funnel_pp3.csv", REPORT_DIR / "flag_summary_pp3.csv",
                              REPORT_DIR / "missing_text_check_pp3.csv")},
    }
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    df = step1_load_validate()
    original_rows = len(df)
    df = step2_clean_and_flag(df)
    df = step3_duplicates(df)
    df = step3b_repeat_author(df)
    df = step4_thread_context(df)
    df = step4b_relevance(df)
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    df.drop(columns=["created_at"]).to_csv(INTERIM_FILE, index=False, encoding="utf-8",
                                           quoting=csv.QUOTE_ALL)  # flags only; no model text yet
    df = step5_model_text(df)
    if len(df) != original_rows or not df.text_raw.equals(df.text) or df.unit_id.nunique() != len(df):
        raise AssertionError("Rows, IDs, or raw text changed during preprocessing")
    flags = step6_write_reports(df)
    step6b_audit_sample(df)
    # Reports are written before the manifest so their hashes can be recorded.
    step7_write_outputs(df, flags)
    for key in ("units", "flag_text_missing", "flag_no_words", "flag_offtopic", "flag_bot", "flag_campaign", "flag_repeat_author", "flag_campaign_on_30_sep",
                "rows_in_identical_text_groups", "flag_context_needed", "in_all", "in_clean", "not_relevant_among_in_clean",
                "in_clean_own_mention", "in_clean_root_and_cue_rejected", "short_text_in_final", "in_final"):
        print(f"{key}={flags[key]}")


if __name__ == "__main__":
    main()
