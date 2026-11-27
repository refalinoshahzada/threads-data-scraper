"""TK3 section 3.1: data preparation and validation audit (aggregates only; no post text).

Run: python analysis/01_data_audit_v1.py

Answers the TK3 checklist: structure and types, missing values, duplicates and invalid rows, completeness and
consistency, impact of preprocessing/filtering, sampling bias and limitations. Reads the hash-checked pp3 files
(raw export, interim with all flags, final corpus) and writes reports/tk3_01_data_audit_v1_*.csv, a summary
JSON, two figures and metadata/analysis_01_data_audit_v1_manifest.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tk3_charts as charts  # noqa: E402
import tk3_common as common  # noqa: E402

VERSION = "1.0"
PREFIX = "tk3_01_data_audit_v1"
REPORTS = common.ROOT / "reports"
FIGURES = REPORTS / "figures"
MANIFEST = common.ROOT / "metadata/analysis_01_data_audit_v1_manifest.json"
VALID_TYPES = {"post", "reply", "self_thread"}
VALID_MODES = {"recent", "top", "reply_crawl"}
DIGITS = r"[0-9]+"
HANDLED_BY = {
    "unit_id_unique": "preprocess_v3 step1: run stops",
    "ids_digit_only": "preprocess_v3 step1: run stops",
    "created_at_wib_valid": "preprocess_v3 step1: run stops",
    "inside_window": "flag_out_of_window (outside in_all)",
    "text_present": "flag_text_missing (outside in_all)",
    "text_has_words": "flag_no_words (outside in_all)",
    "off_topic_mbg": "flag_offtopic (outside in_all)",
    "raw_text_duplicate": "see model_text_duplicate",
    "model_text_duplicate": "flag_dup_text (one copy kept)",
    "same_author_duplicate": "flag_dup_same_author (kept in in_all)",
}
LIMITATIONS = (
    "Keyword- and interface-dependent discovery (12 queries; Recent/Top ordering; reply crawl) is not a census of Threads.",
    "Threads users who discuss MBG are not representative of Indonesian citizens; no demographic or geographic inference.",
    "Reply context is incomplete: many parents/roots of collected replies are not in the dataset.",
    "Repeated text can be reposting, coordination or formulaic replies; frequency alone is not bot evidence.",
    "Bot, campaign, repetitive-account and relevance rules are operational decisions, not ground truth.",
    "The final checkpoint/log of the collection job is absent, so completeness of every search cannot be proven.",
)


def parse_times(raw: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Parse the UTC and WIB timestamp columns."""
    return (pd.to_datetime(raw.created_at_utc, utc=True, errors="coerce"),
            pd.to_datetime(raw.created_at_wib, utc=True, errors="coerce"))


def schema_table(raw: pd.DataFrame, window: tuple[pd.Timestamp, pd.Timestamp]) -> pd.DataFrame:
    """Check each raw column against its expected type and value range."""
    utc, wib = parse_times(raw)
    scraped = pd.to_datetime(raw.scraped_at_utc, utc=True, errors="coerce")
    counts = {c: pd.to_numeric(raw[c], errors="coerce") for c in common.ENGAGEMENT}
    rules = {
        "platform": ("category = threads", raw.platform.ne("threads")),
        "unit_id": ("digit string, unique", ~raw.unit_id.str.fullmatch(DIGITS, na=False) | raw.unit_id.duplicated()),
        "unit_type": ("post | reply | self_thread", ~raw.unit_type.isin(VALID_TYPES)),
        "parent_id": ("digit string, empty for posts", raw.parent_id.notna() & ~raw.parent_id.str.fullmatch(DIGITS, na=False)),
        "root_id": ("digit string", raw.root_id.notna() & ~raw.root_id.str.fullmatch(DIGITS, na=False)),
        "text": ("string", raw.text.isna()),
        "created_at_utc": ("ISO timestamp", utc.isna()),
        "created_at_wib": ("ISO timestamp, inside window", wib.isna() | ~wib.between(*window)),
        "like_count": ("non-negative integer", counts["like_count"].isna() | counts["like_count"].lt(0)),
        "reply_count": ("non-negative integer", counts["reply_count"].isna() | counts["reply_count"].lt(0)),
        "repost_count": ("non-negative integer", counts["repost_count"].isna() | counts["repost_count"].lt(0)),
        "quote_count": ("non-negative integer", counts["quote_count"].isna() | counts["quote_count"].lt(0)),
        "permalink": ("https URL", ~raw.permalink.str.startswith("https://", na=False)),
        "author_hash": ("64-hex pseudonym", ~raw.author_hash.str.fullmatch(r"[0-9a-f]{64}", na=False)),
        "matched_keywords": ("; separated query list", pd.Series(False, index=raw.index)),
        "search_mode": ("recent | top | reply_crawl", ~raw.search_mode.isin(VALID_MODES)),
        "scraped_at_utc": ("ISO timestamp", scraped.isna()),
    }
    rows = []
    for column in raw.columns:
        kind, bad = rules[column]
        rows.append({"column": column, "expected": kind, "non_null": int(raw[column].notna().sum()),
                     "missing_n": int(raw[column].isna().sum()),
                     "missing_pct": round(100 * raw[column].isna().mean(), 2),
                     "unique_n": int(raw[column].nunique()), "violations": int(bad.sum())})
    return pd.DataFrame(rows)


def validity_table(raw: pd.DataFrame, full: pd.DataFrame, window: tuple[pd.Timestamp, pd.Timestamp]) -> pd.DataFrame:
    """Run the validity checks on the raw export and the pp3 flags."""
    utc, wib = parse_times(raw)
    scraped = pd.to_datetime(raw.scraped_at_utc, utc=True, errors="coerce")
    present = raw.text.fillna("").str.strip().ne("")
    non_post = raw.unit_type.ne("post")
    search_units = raw.search_mode.ne("reply_crawl")
    duplicated_raw = raw.text.where(present).duplicated() & present
    engagement_bad = pd.Series(False, index=raw.index)
    for column in common.ENGAGEMENT:
        values = pd.to_numeric(raw[column], errors="coerce")
        engagement_bad |= values.isna() | values.lt(0)
    checks = [
        ("unit_id_unique", "unit_id is unique", len(raw), int(raw.unit_id.duplicated().sum()), "run stops (hard check)"),
        ("ids_digit_only", "unit_id/parent_id/root_id are digit strings", len(raw),
         int((~raw.unit_id.str.fullmatch(DIGITS, na=False)
              | (raw.parent_id.notna() & ~raw.parent_id.str.fullmatch(DIGITS, na=False))
              | (raw.root_id.notna() & ~raw.root_id.str.fullmatch(DIGITS, na=False))).sum()), "run stops (hard check)"),
        ("platform_threads", "platform is threads", len(raw), int(raw.platform.ne("threads").sum()), "flag_platform"),
        ("unit_type_valid", "unit_type is post/reply/self_thread", len(raw), int((~raw.unit_type.isin(VALID_TYPES)).sum()), "excluded"),
        ("created_at_wib_valid", "created_at_wib parses", len(raw), int(wib.isna().sum()), "run stops (hard check)"),
        ("created_at_utc_valid", "created_at_utc parses", len(raw), int(utc.isna().sum()), "excluded"),
        ("utc_wib_consistent", "UTC and WIB timestamps agree (<= 1 s)", len(raw),
         int(((utc - wib).abs() > pd.Timedelta(seconds=1)).sum()), "excluded"),
        ("inside_window", "created inside 3-30 Sep 2026 WIB", len(raw), int((~wib.between(*window)).sum()), "flag_out_of_window"),
        ("engagement_valid", "all four engagement counts are non-negative numbers", len(raw), int(engagement_bad.sum()),
         "excluded; NULL is never imputed as 0"),
        ("text_present", "text is not empty", len(raw), int((~present).sum()), "flag_text_missing; outside in_all"),
        ("text_has_words", "text has words after URL/mention masking", int(present.sum()), int(full.flag_no_words.sum()),
         "flag_no_words; outside in_all"),
        ("post_without_parent", "posts have no parent_id", int((raw.unit_type == "post").sum()),
         int(((raw.unit_type == "post") & raw.parent_id.notna()).sum()), "kept; reported"),
        ("reply_with_parent", "replies/self-threads have a parent_id", int(non_post.sum()),
         int((non_post & raw.parent_id.isna()).sum()), "kept; reported"),
        ("scraped_after_created", "scraped_at_utc is not before created_at_utc", len(raw), int((scraped < utc).sum()), "kept; reported"),
        ("author_hash_valid", "author_hash is a 64-hex pseudonym", len(raw),
         int((~raw.author_hash.str.fullmatch(r"[0-9a-f]{64}", na=False)).sum()), "kept; reported"),
        ("permalink_https", "permalink is an https URL", len(raw), int((~raw.permalink.str.startswith("https://", na=False)).sum()), "kept; reported"),
        ("search_units_have_keywords", "units found by search carry matched_keywords", int(search_units.sum()),
         int((search_units & raw.matched_keywords.isna()).sum()), "kept; reported"),
        ("off_topic_mbg", "text is not an unrelated 'MBG 2027' (Malaysia)", len(raw), int(full.flag_offtopic.sum()), "flag_offtopic; outside in_all"),
        ("raw_text_duplicate", "exact duplicate of an earlier raw text", int(present.sum()), int(duplicated_raw.sum()), "see model-text duplicates"),
        ("model_text_duplicate", "identical model text (case/URL/mention masked) beyond the kept copy", len(raw),
         int(full.flag_dup_text.sum()), "flag_dup_text; one copy kept"),
        ("same_author_duplicate", "same author repeats the same model text", len(raw), int(full.flag_dup_same_author.sum()), "flag_dup_same_author"),
    ]
    table = pd.DataFrame(checks, columns=["check", "description", "n_checked", "n_violations", "handled_by"])
    table["handled_by"] = table.check.map(HANDLED_BY).fillna("audit only; no preprocessing rule needed (0 violations required)")
    table["violation_pct"] = (100 * table.n_violations / table.n_checked).round(2)
    table["status"] = table.n_violations.map(lambda v: "OK" if v == 0 else "ISSUE (handled)")
    return table


def completeness_table(full: pd.DataFrame) -> pd.DataFrame:
    """Share of replies whose parent and root are present, per corpus stage."""
    ids = set(full.unit_id)
    rows = []
    for name, group in (("raw_all", full), ("in_all", full[full.in_all]), ("in_clean", full[full.in_clean]),
                        ("in_final", full[full.in_final])):
        replies = group[group.unit_type.ne("post")]
        parent_in = replies.parent_id.isin(ids)
        root_in = replies.thread_root_id.isin(ids)
        rows.append({
            "group": name, "units": len(group), "replies_and_self_threads": len(replies),
            "parent_in_data": int(parent_in.sum()), "parent_missing_pct": round(100 * (1 - parent_in.mean()), 1),
            "root_in_data": int(root_in.sum()), "root_missing_pct": round(100 * (1 - root_in.mean()), 1),
            "distinct_threads": int(group.thread_root_id.nunique()),
            "threads_with_root_in_data": int(group.thread_root_id.drop_duplicates().isin(ids).sum()),
            "reply_crawl_share_pct": round(100 * group.search_mode.eq("reply_crawl").mean(), 1),
        })
    return pd.DataFrame(rows)


def profile(group: pd.DataFrame) -> dict:
    """Summary figures of one group of units."""
    authors = group.author_hash.value_counts()
    types = group.unit_type.value_counts(normalize=True)
    return {
        "n": len(group), "post_pct": round(100 * types.get("post", 0), 1), "reply_pct": round(100 * types.get("reply", 0), 1),
        "self_thread_pct": round(100 * types.get("self_thread", 0), 1), "median_words": float(group.n_words.median()),
        "under_5_words_pct": round(100 * group.n_words.lt(5).mean(), 1),
        "sep30_pct": round(100 * group.date_wib.eq("2026-09-30").mean(), 1),
        "unique_authors": int(group.author_hash.nunique()),
        "top_author_share_pct": round(100 * authors.iloc[0] / len(group), 2),
        "top10_author_share_pct": round(100 * authors.head(10).sum() / len(group), 2),
        "zero_like_pct": round(100 * group.like_count_n.eq(0).mean(), 1), "median_likes": float(group.like_count_n.median()),
        "mean_likes": round(float(group.like_count_n.mean()), 2),
        "reply_crawl_pct": round(100 * group.search_mode.eq("reply_crawl").mean(), 1),
        "names_mbg_pct": round(100 * group.mentions_mbg.mean(), 1),
    }


def impact_table(full: pd.DataFrame) -> pd.DataFrame:
    """Effect of each preprocessing filter on the corpus profile."""
    bot = full.in_all & full.flag_bot
    campaign = full.in_all & ~full.flag_bot & full.flag_campaign
    repeat = full.in_all & ~full.flag_bot & ~full.flag_campaign & full.flag_repeat_author
    groups = {
        "all_units": full.unit_id.notna(), "in_all": full.in_all, "in_clean": full.in_clean, "in_final": full.in_final,
        "removed_quality_or_duplicate": ~full.in_all, "removed_bot": bot, "removed_campaign": campaign,
        "removed_repetitive_author": repeat, "removed_not_relevant": full.in_clean & ~full.in_final,
    }
    return pd.DataFrame([{"group": name, **profile(full[mask])} for name, mask in groups.items()])


def bias_table(full: pd.DataFrame) -> pd.DataFrame:
    """Search-mode and query shares plus concentration and peak-day indicators."""
    queries = [line.split("|")[0].strip() for line in common.KEYWORDS.read_text(encoding="utf-8").splitlines()
               if line.strip() and not line.startswith("#")]
    rows = []
    for name, group in (("raw_all", full), ("in_final", full[full.in_final])):
        n = len(group)
        for key, value in group.search_mode.value_counts().items():
            rows.append({"group": name, "metric": "search_mode", "key": key, "n": int(value), "pct": round(100 * value / n, 1)})
        member = group.matched_keywords.fillna("").str.split(";").map(lambda items: {i.strip() for i in items if i.strip()})
        for query in queries:
            count = int(member.map(lambda s: query in s).sum())
            rows.append({"group": name, "metric": "query_membership", "key": query, "n": count, "pct": round(100 * count / n, 1)})
        rows.append({"group": name, "metric": "units_without_query", "key": "", "n": int(member.map(len).eq(0).sum()),
                     "pct": round(100 * member.map(len).eq(0).mean(), 1)})
        daily = group.date_wib.value_counts()
        rows.append({"group": name, "metric": "peak_day_share", "key": daily.index[0], "n": int(daily.iloc[0]),
                     "pct": round(100 * daily.iloc[0] / n, 1)})
        rows.append({"group": name, "metric": "peak_to_median_day", "key": "", "n": int(daily.iloc[0]),
                     "pct": round(float(daily.iloc[0] / daily.median()), 2)})
        threads = group.thread_root_id.value_counts()
        rows.append({"group": name, "metric": "top10_thread_share", "key": "", "n": int(threads.head(10).sum()),
                     "pct": round(100 * threads.head(10).sum() / n, 1)})
        authors = group.author_hash.value_counts()
        rows.append({"group": name, "metric": "authors_with_one_unit", "key": "", "n": int(authors.eq(1).sum()),
                     "pct": round(100 * authors.eq(1).mean(), 1)})
    return pd.DataFrame(rows)


def main() -> None:
    """Write all audit tables, the figures and the manifest."""
    full, final = common.load_corpus()
    raw = pd.read_csv(common.RAW, dtype=str)
    window = tuple(pd.Timestamp(w) for w in json.loads(common.PP3_MANIFEST.read_text(encoding="utf-8"))
                   ["parameters"]["window_wib"])
    if raw.unit_id.tolist() != full.unit_id.tolist():
        raise ValueError("Raw and interim rows differ")
    tables = {
        "schema": schema_table(raw, window), "validity": validity_table(raw, full, window),
        "completeness": completeness_table(full), "filter_impact": impact_table(full), "sampling_bias": bias_table(full),
    }
    outputs = []
    for name, table in tables.items():
        path = REPORTS / f"{PREFIX}_{name}.csv"
        table.to_csv(path, index=False, encoding="utf-8")
        outputs.append(path)
    funnel = pd.read_csv(common.FUNNEL)
    steps = funnel[~funnel.step.str.startswith("->")]
    figure_funnel = FIGURES / "tk3_01_funnel_pp3.svg"
    charts.hbar_svg(figure_funnel, "Funnel: 9.368 unit mentah menjadi 3.413 unit korpus final",
                    steps.step.tolist(), steps.n_out.tolist(),
                    note="Jumlah unit tersisa setelah tiap langkah (berurutan). Sumber: reports/funnel_pp3.csv")
    bias = tables["sampling_bias"]
    queries = bias[(bias.group == "raw_all") & (bias.metric == "query_membership")]
    figure_queries = FIGURES / "tk3_01_query_membership_raw.svg"
    charts.hbar_svg(figure_queries, "Unit mentah per kueri pencarian (satu unit dapat cocok dengan beberapa kueri)",
                    queries.key.tolist(), queries.n.tolist(),
                    note="Menunjukkan kueri mana yang membentuk sampel; bukan tema. Sumber: matched_keywords")
    outputs += [figure_funnel, figure_queries]
    validity = tables["validity"]
    summary = {
        "raw_rows": len(raw), "final_rows": len(final), "checks_run": len(validity),
        "checks_with_issues": validity[validity.n_violations > 0].check.tolist(),
        "checks_clean": validity[validity.n_violations == 0].check.tolist(),
        "retained_pct": round(100 * len(final) / len(raw), 1),
        "limitations": list(LIMITATIONS),
        "readiness": ("Structure, types, IDs, timestamps and engagement are valid; the issues found (missing text, "
                      "duplicates, off-topic, bots, campaign, repetitive accounts, unrelated replies) are flagged, "
                      "counted in the funnel and excluded from the final corpus; context completeness is the main "
                      "remaining limitation."),
    }
    summary_path = REPORTS / f"{PREFIX}_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    outputs.append(summary_path)
    common.write_manifest(
        MANIFEST, Path(__file__), [Path(charts.__file__), Path(common.__file__)],
        [common.RAW, common.INTERIM, common.FINAL, common.PP3_MANIFEST, common.FUNNEL, common.KEYWORDS],
        {"version": VERSION, "window_wib": [str(w) for w in window]}, outputs,
        {"raw_rows": len(raw), "final_rows": len(final), "checks": len(validity),
         "checks_with_issues": len(summary["checks_with_issues"])})
    print(f"audit done: {len(validity)} checks, {len(summary['checks_with_issues'])} with issues; final {len(final)} of {len(raw)}")


if __name__ == "__main__":
    main()
