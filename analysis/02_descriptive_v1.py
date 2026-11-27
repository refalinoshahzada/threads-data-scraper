"""TK3 section 3.2: descriptive analytics of the pp3 corpus (aggregates only; no post text).

Run: python analysis/02_descriptive_v1.py

Measures chosen for the research questions (sentiment toward the MBG 2027 budget, themes, their relation):
dataset characteristics, temporal pattern, content characteristics (frequent terms, hashtags, lexical indicators),
engagement distribution and thread structure. A user-user network was not collected, so network measures are
limited to reply-thread structure. Writes reports/tk3_02_descriptive_v1_*.csv, figures and a manifest.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tk3_charts as charts  # noqa: E402
import tk3_common as common  # noqa: E402

VERSION = "1.0"
PREFIX = "tk3_02_descriptive_v1"
REPORTS = common.ROOT / "reports"
FIGURES = REPORTS / "figures"
MANIFEST = common.ROOT / "metadata/analysis_02_descriptive_v1_manifest.json"
TOP_N = 20
MIN_TOKEN_LEN = 3
INDICATORS = {
    "angka_anggaran (triliun/miliar/Rp)": r"triliun|miliar|\brp\s?\d|\b\d+\s?t\b",
    "pendidikan (sekolah/guru/siswa)": r"pendidikan|sekolah|guru|siswa|murid|beasiswa",
    "efisiensi_pemangkasan": r"efisien|pangkas|dipotong|potong|hemat",
    "keracunan_mutu_makanan": r"keracun|basi|mentah|higien|kualitas",
    "korupsi_transparansi": r"korup|mark ?up|transparan|audit|kpk",
    "utang_apbn_pajak": r"utang|hutang|apbn|defisit|pajak",
}
LIKE_BINS = [(0, 0, "0"), (1, 1, "1"), (2, 2, "2"), (3, 5, "3-5"), (6, 10, "6-10"), (11, 50, "11-50"),
             (51, 100, "51-100"), (101, 10 ** 9, ">100")]
THREAD_BINS = [(1, 1, "1"), (2, 2, "2"), (3, 5, "3-5"), (6, 10, "6-10"), (11, 10 ** 9, ">10")]
EMOJI_TOKEN = re.compile(r":[a-z0-9_&.'’()-]+:")


def stopwords() -> set[str]:
    """Load the Indonesian stopword list."""
    return {w.strip().lower() for w in common.STOPWORDS.read_text(encoding="utf-8").splitlines() if w.strip()}


def query_tokens() -> set[str]:
    """Words of the search queries, excluded from term counts."""
    tokens = set()
    for line in common.KEYWORDS.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            tokens |= set(re.findall(r"[a-z0-9]+", line.split("|")[0].lower()))
    return tokens


def tokens_of(text: str, stop: set[str]) -> list[str]:
    """Lowercase word tokens of a text without stopwords, query words and numbers."""
    text = EMOJI_TOKEN.sub(" ", text.lower())
    words = re.findall(r"[a-z0-9_]+", text)
    return [w for w in words if w not in ("httpurl", "user") and w not in stop and len(w) >= MIN_TOKEN_LEN and not w.isdigit()]


def characteristics(full: pd.DataFrame) -> pd.DataFrame:
    """Size, author and thread concentration of the raw and final corpus."""
    rows = []
    for name, group in (("raw_all", full), ("in_final", full[full.in_final])):
        per_author = group.author_hash.value_counts()
        types = group.unit_type.value_counts()
        values = {
            "units": len(group), "posts": int(types.get("post", 0)), "replies": int(types.get("reply", 0)),
            "self_threads": int(types.get("self_thread", 0)), "unique_authors_pseudonym": int(per_author.size),
            "unique_threads": int(group.thread_root_id.nunique()),
            "units_per_author_mean": round(float(per_author.mean()), 2), "units_per_author_median": float(per_author.median()),
            "units_per_author_max": int(per_author.max()), "authors_with_5plus_units": int((per_author >= 5).sum()),
            "total_likes": int(group.like_count_n.sum()), "total_replies_count": int(group.reply_count_n.sum()),
            "total_reposts": int(group.repost_count_n.sum()), "total_quotes": int(group.quote_count_n.sum()),
            "units_with_any_like_pct": round(100 * group.like_count_n.gt(0).mean(), 1),
        }
        rows += [{"group": name, "metric": k, "value": v} for k, v in values.items()]
    return pd.DataFrame(rows)


def temporal(full: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Unit counts per day, hour and weekday."""
    final = full[full.in_final]
    days = pd.date_range("2026-09-03", "2026-09-30").strftime("%Y-%m-%d")
    daily = pd.DataFrame({"date_wib": days})
    daily["raw_all"] = daily.date_wib.map(full.date_wib.value_counts()).fillna(0).astype(int)
    daily["in_clean"] = daily.date_wib.map(full[full.in_clean].date_wib.value_counts()).fillna(0).astype(int)
    daily["final"] = daily.date_wib.map(final.date_wib.value_counts()).fillna(0).astype(int)
    for kind in ("post", "reply", "self_thread"):
        daily[f"final_{kind}"] = daily.date_wib.map(final[final.unit_type == kind].date_wib.value_counts()).fillna(0).astype(int)
    daily["final_share_pct"] = (100 * daily.final / daily.final.sum()).round(2)
    daily["final_cumulative_pct"] = daily.final_share_pct.cumsum().round(1)
    hourly = pd.DataFrame({"hour_wib": range(24)})
    hourly["raw_all"] = hourly.hour_wib.map(full.created.dt.hour.value_counts()).fillna(0).astype(int)
    hourly["final"] = hourly.hour_wib.map(final.created.dt.hour.value_counts()).fillna(0).astype(int)
    weekday = pd.DataFrame({"weekday": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]})
    names = full.created.dt.day_name().str[:3]
    weekday["raw_all"] = weekday.weekday.map(names.value_counts()).fillna(0).astype(int)
    weekday["final"] = weekday.weekday.map(names[full.in_final].value_counts()).fillna(0).astype(int)
    return {"daily": daily, "hourly": hourly, "weekday": weekday}


def content(final: pd.DataFrame, full: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Length, top terms, hashtags and lexical indicators."""
    stop, queries = stopwords(), query_tokens()
    docs = [tokens_of(t, stop) for t in final.text_model]
    n = len(docs)
    uni, bi = Counter(), Counter()
    for tokens in docs:
        uni.update(set(tokens))
        bi.update(set(zip(tokens, tokens[1:])))
    rows = []
    for rank, (term, count) in enumerate(uni.most_common(TOP_N), 1):
        rows.append({"list": "unigram_all", "rank": rank, "term": term, "units": count, "pct": round(100 * count / n, 1)})
    excl = [(t, c) for t, c in uni.most_common() if t not in queries][:TOP_N]
    for rank, (term, count) in enumerate(excl, 1):
        rows.append({"list": "unigram_excluding_query_words", "rank": rank, "term": term, "units": count, "pct": round(100 * count / n, 1)})
    for rank, (pair, count) in enumerate([(p, c) for p, c in bi.most_common() if not set(p) & queries][:TOP_N], 1):
        rows.append({"list": "bigram_excluding_query_words", "rank": rank, "term": " ".join(pair), "units": count, "pct": round(100 * count / n, 1)})
    hashtags = []
    for name, group in (("raw_all", full), ("in_final", full[full.in_final])):
        counter = Counter()
        for text in group.text_clean:
            counter.update(set(re.findall(r"#\w+", text.lower())))
        for rank, (tag, count) in enumerate(counter.most_common(TOP_N), 1):
            hashtags.append({"group": name, "rank": rank, "hashtag": tag, "units": count, "pct": round(100 * count / len(group), 1)})
    lex = []
    for label, pattern in INDICATORS.items():
        for name, group in (("raw_all", full), ("in_final", full[full.in_final])):
            hit = group.text_clean.str.lower().str.contains(pattern, regex=True)
            lex.append({"indicator": label, "group": name, "units": int(hit.sum()), "pct": round(100 * hit.mean(), 1)})
    length = []
    sub = full[full.in_final]
    for kind, group in [("all", sub)] + [(k, sub[sub.unit_type == k]) for k in ("post", "reply", "self_thread")]:
        q = group.n_words.quantile([0.25, 0.5, 0.75, 0.9])
        length.append({"unit_type": kind, "n": len(group), "p25": q[0.25], "median": q[0.5], "p75": q[0.75], "p90": q[0.9],
                       "max": int(group.n_words.max()), "under_5_words_pct": round(100 * group.n_words.lt(5).mean(), 1)})
    return {"terms": pd.DataFrame(rows), "hashtags": pd.DataFrame(hashtags), "lexical_indicators": pd.DataFrame(lex),
            "length": pd.DataFrame(length)}


def engagement(full: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Engagement distribution and concentration by unit type."""
    final = full[full.in_final]
    rows, conc = [], []
    for kind, group in [("all", final)] + [(k, final[final.unit_type == k]) for k in ("post", "reply", "self_thread")]:
        for metric in common.ENGAGEMENT:
            v = group[metric + "_n"]
            rows.append({"unit_type": kind, "metric": metric, "n": len(group), "zero_pct": round(100 * v.eq(0).mean(), 1),
                         "mean": round(float(v.mean()), 2), "median": float(v.median()), "p75": float(v.quantile(.75)),
                         "p90": float(v.quantile(.9)), "p99": float(v.quantile(.99)), "max": int(v.max()), "total": int(v.sum())})
    for metric in common.ENGAGEMENT:
        v = final[metric + "_n"].sort_values(ascending=False)
        total = v.sum()
        conc.append({"metric": metric, "total": int(total), "top10_units_share_pct": round(100 * v.head(10).sum() / total, 1),
                     "top1pct_units_share_pct": round(100 * v.head(max(1, len(v) // 100)).sum() / total, 1),
                     "top10pct_units_share_pct": round(100 * v.head(len(v) // 10).sum() / total, 1)})
    likes = final.like_count_n
    bins = [{"likes": label, "units": int(likes.between(lo, hi).sum()), "pct": round(100 * likes.between(lo, hi).mean(), 1)}
            for lo, hi, label in LIKE_BINS]
    return {"engagement": pd.DataFrame(rows), "engagement_concentration": pd.DataFrame(conc), "likes_bins": pd.DataFrame(bins)}


def thread_structure(full: pd.DataFrame) -> pd.DataFrame:
    """Thread sizes and whether thread roots are in the dataset."""
    final = full[full.in_final]
    ids = set(full.unit_id)
    sizes = final.thread_root_id.value_counts()
    rows = [{"measure": f"threads with {label} unit(s) in final", "threads": int(sizes.between(lo, hi).sum()),
             "units": int(sizes[sizes.between(lo, hi)].sum())} for lo, hi, label in THREAD_BINS]
    rows.append({"measure": "largest thread (units in final)", "threads": 1, "units": int(sizes.max())})
    rows.append({"measure": "final units that are the thread root", "threads": 0, "units": int((final.unit_id == final.thread_root_id).sum())})
    rows.append({"measure": "final threads whose root is in the dataset", "threads": int(pd.Series(sizes.index).isin(ids).sum()), "units": 0})
    rows.append({"measure": "final threads whose root is NOT in the dataset", "threads": int((~pd.Series(sizes.index).isin(ids)).sum()), "units": 0})
    return pd.DataFrame(rows)


def main() -> None:
    """Write all descriptive tables, the figures and the manifest."""
    full, final = common.load_corpus()
    final = final.merge(full[["unit_id", "text_clean"]], on="unit_id", how="left")
    tables: dict[str, pd.DataFrame] = {"characteristics": characteristics(full), "thread_structure": thread_structure(full)}
    tables.update(temporal(full))
    tables.update(content(final, full))
    tables.update(engagement(full))
    outputs = []
    for name, table in tables.items():
        path = REPORTS / f"{PREFIX}_{name}.csv"
        table.to_csv(path, index=False, encoding="utf-8")
        outputs.append(path)
    daily, hourly = tables["daily"], tables["hourly"]
    fig = lambda name: FIGURES / f"tk3_02_{name}.svg"
    charts.stacked_bar_svg(fig("daily_final_by_type"), "Unit korpus final per hari (WIB), menurut jenis unit", daily.date_wib.str[5:].tolist(),
                           {"post": daily.final_post.tolist(), "reply": daily.final_reply.tolist(),
                            "self_thread": daily.final_self_thread.tolist()},
                           ylabel="jumlah unit", note="n = 3.413. Pola harian dipengaruhi cakupan pencarian/crawl, bukan hanya aktivitas publik.", label_every=2)
    charts.bar_svg(fig("hourly_final"), "Unit korpus final menurut jam terbit (WIB)", [f"{h:02d}" for h in hourly.hour_wib],
                   hourly.final.tolist(), ylabel="jumlah unit", note="n = 3.413. Jam pada zona WIB.")
    bins = tables["likes_bins"]
    charts.bar_svg(fig("likes_distribution"), "Distribusi jumlah like per unit (korpus final)", bins.likes.tolist(), bins.units.tolist(),
                   ylabel="jumlah unit", note="Sangat miring ke nol; sumbu x berupa kelas jumlah like.")
    terms = tables["terms"]
    top = terms[terms.list == "unigram_excluding_query_words"].head(15)
    charts.hbar_svg(fig("top_terms"), "15 istilah paling sering (jumlah unit; kata kueri dan stopword dibuang)", top.term.tolist(), top.units.tolist(),
                    note="Frekuensi dokumen, bukan tema. n = 3.413 unit.")
    tags = tables["hashtags"]
    tags = tags[tags.group == "in_final"].head(12)
    charts.hbar_svg(fig("top_hashtags"), "Hashtag paling sering di korpus final (jumlah unit)", tags.hashtag.tolist(), tags.units.tolist(),
                    note="Hashtag kampanye sudah dikeluarkan dari korpus final.")
    lex = tables["lexical_indicators"]
    lex = lex[lex.group == "in_final"]
    charts.hbar_svg(fig("lexical_indicators"), "Indikator leksikal (% unit korpus final)", lex.indicator.tolist(), lex.pct.tolist(),
                    note="Indikator kata, bukan topik; satu unit dapat cocok dengan beberapa indikator.")
    outputs += sorted(FIGURES.glob("tk3_02_*.svg"))
    c = tables["characteristics"]
    get = lambda g, m: c[(c.group == g) & (c.metric == m)].value.iloc[0]
    peak = daily.sort_values("final", ascending=False).head(3)
    summary = {
        "final_units": int(get("in_final", "units")), "unique_authors": int(get("in_final", "unique_authors_pseudonym")),
        "unique_threads": int(get("in_final", "unique_threads")), "peak_days": dict(zip(peak.date_wib, peak.final.astype(int))),
        "network_note": "No user-user network was collected; only reply-thread structure is described.",
        "indicators_are_not_topics": True,
    }
    summary_path = REPORTS / f"{PREFIX}_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    outputs.append(summary_path)
    common.write_manifest(
        MANIFEST, Path(__file__), [Path(charts.__file__), Path(common.__file__)],
        [common.RAW, common.INTERIM, common.FINAL, common.PP3_MANIFEST, common.STOPWORDS, common.KEYWORDS],
        {"version": VERSION, "top_n": TOP_N, "min_token_len": MIN_TOKEN_LEN, "indicators": INDICATORS}, outputs,
        {"final_units": summary["final_units"], "tables": len(tables), "figures": len(list(FIGURES.glob('tk3_02_*.svg')))})
    print(f"descriptive done: {len(tables)} tables, {len(list(FIGURES.glob('tk3_02_*.svg')))} figures, final {summary['final_units']}")


if __name__ == "__main__":
    main()
