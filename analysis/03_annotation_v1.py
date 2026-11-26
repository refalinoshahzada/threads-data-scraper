"""TK3 stage 03: annotation data for the sentiment model (guide tk3_v2, three AI personas).

Run: python analysis/03_annotation_v1.py <stage>
  import          validate the batch-1 vote files and keep the units that exist in the current pp3 corpus
  sample          draw batch 2 from the units not yet read: 150 uniform random + every unit with a support cue
  consensus       2-of-3 majority over batch 1 + batch 2, quality gates (kappa, set-aside rate, persona drift)
  audit-prepare   blind re-read set: every consensus-positive unit + 30 random 2-of-3 units
  audit-summarize compare the re-read with the consensus; flag contested positives
  split           keep 25% of the corpus as labeled data (all positives; negatif/netral thinned at random),
                  then train/validation/test (70/15/15) with no thread/author/duplicate leakage

Votes come from AI annotators, never humans. Original vote files are never edited; every later stage is
recomputed from them. Reports contain aggregates only; per-unit files stay under data/analysis/.
"""
from __future__ import annotations

import csv
import itertools
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tk3_common as common  # noqa: E402

VERSION = "1.0"
ROOT = common.ROOT
DATA = ROOT / "data/analysis/03_annotation_v1"
REPORTS = ROOT / "reports"
PREFIX = "tk3_03_annotation_v1"
GUIDE, PROTOCOL = ROOT / "docs/annotation_guide.md", ROOT / "docs/annotation_protocol.md"
AGENTS = ("literal", "contextual", "skeptical")
DECISIONS = ("positif", "negatif", "netral", "sisihkan")
LABELS = ("positif", "negatif", "netral")
ASIDE = ("di_luar_sasaran", "konteks_kurang", "arah_tak_terputuskan")
CUES = ("eksplisit", "implisit_konteks", "sarkasme_jelas", "informatif", "pertanyaan", "kutipan")
VOTE_FIELDS = ("unit_id", "agent_id", "guide_version", "sample_version", "decision", "set_aside_reason",
               "evidence_cue", "reason")
BLIND_FIELDS = ("unit_id", "unit_type", "text", "parent_text", "root_text", "context_status")
GUIDE_VERSION = "tk3_v2"
SEED = 20261201
UNIFORM_N = 150
BATCH2_PARTS = ("A", "B")
AUDIT_RANDOM_N = 30
LABELED_SHARE = 0.25  # labeled data = 25% of the corpus; the other 75% is predicted by the model
SPLIT_RATIOS = {"train": 0.70, "validation": 0.15, "test": 0.15}
STANCE_CUE = re.compile(r"\b(?:setuju|dukung|mendukung|bagus|baik|tepat|penting|investasi|lanjut|lanjutkan|teruskan"
                        r"|perlu|wajar|layak|manfaat|apresiasi|mantap|alhamdulillah)\b")
GATES = {"fleiss_min": 0.70, "pairwise_min": 0.60, "aside_min": 0.05, "aside_max": 0.20, "persona_aside_ratio_max": 2.0}
IMPORTED = DATA / "imported/batch1"
BATCH1_PARTS = ("A", "B", "C", "D")
SOURCES = [Path(__file__)]
HELPERS = [Path(common.__file__)]


def manifest_path(stage: str) -> Path:
    return ROOT / f"metadata/analysis_03_annotation_v1_{stage.replace('-', '_')}_manifest.json"


def finish(stage: str, inputs: list[Path], outputs: list[Path], counts: dict, parameters: dict | None = None) -> None:
    common.write_manifest(manifest_path(stage), Path(__file__), HELPERS + [GUIDE, PROTOCOL], inputs,
                          {"version": VERSION, "stage": stage, "guide_version": GUIDE_VERSION, **(parameters or {})},
                          outputs, counts)


def write_csv(path: Path, rows: list[dict], fields: tuple[str, ...]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(rows)


def read_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


# ------------------------------------------------------------------ votes
def validate_votes(rows: list[dict], agent: str, sample_version: str, name: str) -> None:
    for r in rows:
        if tuple(r) != VOTE_FIELDS:
            raise ValueError(f"{name}: columns differ")
        if r["agent_id"] != agent or r["guide_version"] != GUIDE_VERSION or r["sample_version"] != sample_version:
            raise ValueError(f"{name}: vote identity differs")
        if r["decision"] not in DECISIONS:
            raise ValueError(f"{name}: invalid decision")
        if (r["decision"] == "sisihkan") != (r["set_aside_reason"] in ASIDE):
            raise ValueError(f"{name}: set_aside_reason must be valid iff sisihkan")
        if r["decision"] != "sisihkan" and r["evidence_cue"] not in CUES:
            raise ValueError(f"{name}: invalid evidence_cue")
        if len(r["reason"].strip()) < 3:
            raise ValueError(f"{name}: reason missing")


def read_agent_votes(paths: list[Path], agent: str, sample_version: str) -> list[dict]:
    rows = []
    for path in paths:
        rows += read_rows(path)
    validate_votes(rows, agent, sample_version, f"{agent}/{sample_version}")
    ids = [r["unit_id"] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{agent}/{sample_version}: duplicate unit_id")
    return rows


def votes_by_unit(per_agent: dict[str, list[dict]]) -> tuple[list[str], dict[str, dict[str, dict]]]:
    order = [r["unit_id"] for r in per_agent[AGENTS[0]]]
    for agent in AGENTS:
        if [r["unit_id"] for r in per_agent[agent]] != order:
            raise ValueError(f"{agent}: unit order differs from the other personas")
    return order, {a: {r["unit_id"]: r for r in rows} for a, rows in per_agent.items()}


def decide(votes: list[dict]) -> tuple[str, str, int, str]:
    """(status, label, agreeing_votes, set_aside_reason): label needs >= 2 of 3 and must not be 'sisihkan'."""
    (top, count), = Counter(v["decision"] for v in votes).most_common(1)
    if count >= 2 and top != "sisihkan":
        return "labeled", top, count, ""
    reasons = Counter(v["set_aside_reason"] for v in votes if v["decision"] == "sisihkan")
    if count >= 2:
        return "set_aside", "", count, sorted(reasons.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    return "set_aside", "", count, "tanpa_mayoritas"


def fleiss_kappa(rows: list[list[str]]) -> float:
    table = np.array([[r.count(c) for c in DECISIONS] for r in rows], dtype=float)
    n = table.sum(axis=1)[0]
    p_j = table.sum(axis=0) / table.sum()
    p_i = ((table ** 2).sum(axis=1) - n) / (n * (n - 1))
    pe = (p_j ** 2).sum()
    return float((p_i.mean() - pe) / (1 - pe)) if pe < 1 else 1.0


def cohen_kappa(a: list[str], b: list[str]) -> float:
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in set(a) | set(b))
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


# ------------------------------------------------------------ unit views
def unit_view(full: pd.DataFrame) -> dict[str, dict]:
    """Annotator-facing view: own text plus parent/root text when those units are in the dataset."""
    text = dict(zip(full.unit_id, full.text_raw))
    views = {}
    for row in full.itertuples(index=False):
        parent = text.get(row.parent_id, "") if row.parent_id else ""
        root = text.get(row.thread_root_id, "") if row.thread_root_id and row.thread_root_id != row.unit_id else ""
        views[row.unit_id] = {"unit_id": row.unit_id, "unit_type": row.unit_type, "text": row.text_raw,
                              "parent_text": parent, "root_text": root,
                              "context_status": "available" if parent or root or row.unit_type == "post" else "missing"}
    return views


# ----------------------------------------------------------------- stages
def stage_import() -> None:
    full, final = common.load_corpus()
    in_corpus = set(final.unit_id)
    files = {a: [IMPORTED / f"{a}_anno_{p}.csv" for p in BATCH1_PARTS] for a in AGENTS}
    per_agent = {a: read_agent_votes(paths, a, "anno") for a, paths in files.items()}
    order, by_unit = votes_by_unit(per_agent)
    outputs = []
    for agent in AGENTS:
        kept = [r for r in per_agent[agent] if r["unit_id"] in in_corpus]
        path = DATA / f"batch1_in_corpus_{agent}.csv"
        write_csv(path, kept, VOTE_FIELDS)
        outputs.append(path)
    kept_ids = [u for u in order if u in in_corpus]
    report = REPORTS / f"{PREFIX}_batch1_import.csv"
    pd.DataFrame([{"metric": "units_in_batch1_files", "value": len(order)},
                  {"metric": "units_present_in_current_corpus", "value": len(kept_ids)},
                  {"metric": "units_not_in_current_corpus_dropped", "value": len(order) - len(kept_ids)}]
                 ).to_csv(report, index=False)
    outputs.append(report)
    finish("import", [p for ps in files.values() for p in ps] + [common.FINAL, common.PP3_MANIFEST], outputs,
           {"batch1_units": len(order), "in_corpus": len(kept_ids)})
    print(f"batch 1: {len(order)} units in vote files, {len(kept_ids)} present in the pp3 corpus")


def stage_sample() -> None:
    full, final = common.load_corpus()
    batch1_ids = {r["unit_id"] for r in read_rows(DATA / f"batch1_in_corpus_{AGENTS[0]}.csv")}
    unread = sorted(set(final.unit_id) - batch1_ids)
    rng = np.random.default_rng(SEED)
    uniform = [str(u) for u in rng.choice(np.array(unread), UNIFORM_N, replace=False)]
    text = full.set_index("unit_id").text_clean.str.lower()
    rest = [u for u in unread if u not in set(uniform)]
    cue = [u for u in rest if STANCE_CUE.search(text[u])]
    frames = [(u, "uniform_random") for u in uniform] + [(u, "support_cue") for u in cue]
    frames = [frames[i] for i in rng.permutation(len(frames))]
    half = len(frames) // 2
    views = unit_view(full)
    rows = []
    for i, (unit_id, frame) in enumerate(frames):
        rows.append({**views[unit_id], "frame": frame, "part": BATCH2_PARTS[0] if i < half else BATCH2_PARTS[1],
                     "inclusion_probability": f"{UNIFORM_N / len(unread):.6f}" if frame == "uniform_random" else "targeted"})
    sample, blind = DATA / "batch2/sample.csv", DATA / "batch2/blind.csv"
    write_csv(sample, rows, BLIND_FIELDS + ("frame", "part", "inclusion_probability"))
    write_csv(blind, rows, BLIND_FIELDS)
    report = REPORTS / f"{PREFIX}_sampling_frames.csv"
    pd.DataFrame([{"frame": "unread_pool", "n": len(unread), "note": "pp3 final minus units already read in batch 1"},
                  {"frame": "uniform_random", "n": len(uniform), "note": f"simple random draw, inclusion probability {UNIFORM_N / len(unread):.4f}"},
                  {"frame": "support_cue", "n": len(cue), "note": "every remaining unread unit whose text has a support cue word (selection only, never a label)"},
                  {"frame": "batch2_total", "n": len(rows), "note": f"parts {BATCH2_PARTS[0]}/{BATCH2_PARTS[1]}: {half}/{len(rows) - half}"}]
                 ).to_csv(report, index=False)
    finish("sample", [common.FINAL, common.INTERIM] + [DATA / f"batch1_in_corpus_{a}.csv" for a in AGENTS],
           [sample, blind, report], {"unread_pool": len(unread), "uniform": len(uniform), "cue": len(cue), "total": len(rows)},
           {"seed": SEED, "uniform_n": UNIFORM_N, "stance_cue_regex": STANCE_CUE.pattern})
    print(f"batch 2 sample: {len(rows)} units (uniform {len(uniform)}, support cue {len(cue)}); pool {len(unread)}")


def load_all_votes() -> tuple[list[str], dict[str, dict[str, dict]], dict[str, str], dict[str, str], list[Path]]:
    """Return (unit order, votes[agent][unit], batch_of, frame_of, input paths) over batch 1 + batch 2."""
    inputs, votes = [], {a: {} for a in AGENTS}
    batch_of, frame_of, order = {}, {}, []
    paths1 = {a: [DATA / f"batch1_in_corpus_{a}.csv"] for a in AGENTS}
    o1, v1 = votes_by_unit({a: read_agent_votes(p, a, "anno") for a, p in paths1.items()})
    sample2 = read_rows(DATA / "batch2/sample.csv")
    parts2 = {a: [DATA / f"batch2/annotations/parts/{a}_b2_{p}.csv" for p in BATCH2_PARTS] for a in AGENTS}
    o2, v2 = votes_by_unit({a: read_agent_votes(p, a, "b2") for a, p in parts2.items()})
    if o2 != [r["unit_id"] for r in sample2]:
        raise ValueError("Batch-2 vote order does not match the sample")
    for batch, o, v, frames in (("batch1", o1, v1, {}), ("batch2", o2, v2, {r["unit_id"]: r["frame"] for r in sample2})):
        for u in o:
            order.append(u)
            batch_of[u], frame_of[u] = batch, frames.get(u, "batch1_purposive")
        for a in AGENTS:
            votes[a].update(v[a])
    if len(order) != len(set(order)):
        raise ValueError("A unit appears in both batches")
    inputs = [p for ps in paths1.values() for p in ps] + [p for ps in parts2.values() for p in ps] + [DATA / "batch2/sample.csv"]
    return order, votes, batch_of, frame_of, inputs


def gate_rows(name: str, units: list[str], votes: dict, consensus: dict[str, tuple]) -> list[dict]:
    decisions = {a: [votes[a][u]["decision"] for u in units] for a in AGENTS}
    fleiss = fleiss_kappa([[decisions[a][i] for a in AGENTS] for i in range(len(units))])
    pairs = {f"{a}__{b}": cohen_kappa(decisions[a], decisions[b]) for a, b in itertools.combinations(AGENTS, 2)}
    aside = sum(consensus[u][0] == "set_aside" for u in units) / len(units)
    shares = {a: decisions[a].count("sisihkan") / len(units) for a in AGENTS}
    ratio = max(shares.values()) / max(min(shares.values()), 1e-9)
    checks = [("fleiss_kappa_4cat", fleiss, fleiss >= GATES["fleiss_min"]),
              ("min_pairwise_kappa", min(pairs.values()), min(pairs.values()) >= GATES["pairwise_min"]),
              ("set_aside_rate", aside, GATES["aside_min"] <= aside <= GATES["aside_max"]),
              ("persona_set_aside_max_over_min", ratio, ratio <= GATES["persona_aside_ratio_max"])]
    rows = [{"group": name, "n_units": len(units), "gate": g, "value": round(float(v), 4), "passed": bool(p)} for g, v, p in checks]
    rows += [{"group": name, "n_units": len(units), "gate": f"set_aside_share_{a}", "value": round(s, 4), "passed": ""}
             for a, s in shares.items()]
    return rows


def stage_consensus() -> None:
    order, votes, batch_of, frame_of, inputs = load_all_votes()
    consensus = {u: decide([votes[a][u] for a in AGENTS]) for u in order}
    rows = []
    for u in order:
        status, label, count, reason = consensus[u]
        rows.append({"unit_id": u, "batch": batch_of[u], "frame": frame_of[u], "status": status, "label": label,
                     "agreeing_votes": count, "set_aside_reason": reason,
                     **{a: votes[a][u]["decision"] for a in AGENTS}})
    out = DATA / "consensus.csv"
    write_csv(out, rows, ("unit_id", "batch", "frame", "status", "label", "agreeing_votes", "set_aside_reason") + AGENTS)
    gates = []
    for name, units in (("batch1", [u for u in order if batch_of[u] == "batch1"]),
                        ("batch2", [u for u in order if batch_of[u] == "batch2"]), ("all", order)):
        gates += gate_rows(name, units, votes, consensus)
    df = pd.DataFrame(rows)
    counts = (df[df.status == "labeled"].groupby(["batch", "frame"]).label.value_counts().unstack(fill_value=0)
              .reindex(columns=list(LABELS), fill_value=0).reset_index())
    aside = df[df.status == "set_aside"].groupby(["batch", "frame"]).set_aside_reason.value_counts().unstack(fill_value=0).reset_index()
    gate_path, counts_path, aside_path = (REPORTS / f"{PREFIX}_{n}.csv" for n in ("quality_gates", "label_counts", "set_aside_counts"))
    pd.DataFrame(gates).to_csv(gate_path, index=False)
    counts.to_csv(counts_path, index=False)
    aside.to_csv(aside_path, index=False)
    labeled = df[df.status == "labeled"]
    finish("consensus", inputs + [GUIDE], [out, gate_path, counts_path, aside_path],
           {"units": len(df), "labeled": len(labeled), "labels": {k: int(v) for k, v in labeled.label.value_counts().items()}},
           {"gates": GATES})
    print(f"consensus: {len(df)} units, labeled {len(labeled)} {dict(labeled.label.value_counts())}")
    print(pd.DataFrame(gates).query("gate in ['fleiss_kappa_4cat','min_pairwise_kappa','set_aside_rate','persona_set_aside_max_over_min']")
          .to_string(index=False))


def stage_audit_prepare() -> None:
    full, _ = common.load_corpus()
    cons = pd.read_csv(DATA / "consensus.csv", dtype=str, keep_default_na=False)
    positives = cons[(cons.status == "labeled") & (cons.label == "positif")].unit_id.tolist()
    pool = cons[(cons.status == "labeled") & (cons.label != "positif") & (cons.agreeing_votes == "2")].unit_id.tolist()
    rng = np.random.default_rng(SEED + 1)
    randoms = [str(u) for u in rng.choice(np.array(pool), min(AUDIT_RANDOM_N, len(pool)), replace=False)]
    kinds = {u: "positive_check" for u in positives} | {u: "random_2of3_check" for u in randoms}
    ids = [list(kinds)[i] for i in rng.permutation(len(kinds))]
    views = unit_view(full)
    blind, key = DATA / "audit/blind.csv", DATA / "audit/key.csv"
    write_csv(blind, [views[u] for u in ids], BLIND_FIELDS)
    write_csv(key, [{"unit_id": u, "kind": kinds[u]} for u in ids], ("unit_id", "kind"))
    finish("audit-prepare", [DATA / "consensus.csv", common.FINAL, common.INTERIM], [blind, key],
           {"positives": len(positives), "random_2of3": len(randoms)}, {"seed": SEED + 1})
    print(f"audit set: {len(positives)} positives + {len(randoms)} random 2-of-3 units = {len(ids)}")


def stage_audit_summarize() -> None:
    key = pd.read_csv(DATA / "audit/key.csv", dtype=str)
    rows = read_rows(DATA / "audit/verifier.csv")
    validate_votes(rows, "verifier", "audit", "verifier")
    if sorted(r["unit_id"] for r in rows) != sorted(key.unit_id):
        raise ValueError("Verifier coverage differs from the audit set")
    cons = pd.read_csv(DATA / "consensus.csv", dtype=str, keep_default_na=False).set_index("unit_id")
    verdict = {r["unit_id"]: r["decision"] for r in rows}
    out_rows = [{"unit_id": u, "kind": k, "consensus_label": cons.loc[u, "label"], "verifier_decision": verdict[u],
                 "confirmed": verdict[u] == cons.loc[u, "label"]} for u, k in zip(key.unit_id, key.kind)]
    result = DATA / "audit/result.csv"
    write_csv(result, out_rows, ("unit_id", "kind", "consensus_label", "verifier_decision", "confirmed"))
    df = pd.DataFrame(out_rows)
    summary = []
    for kind, group in df.groupby("kind"):
        summary.append({"check": kind, "n": len(group), "confirmed": int(group.confirmed.sum()),
                        "confirmed_pct": round(100 * group.confirmed.mean(), 1)})
        if kind == "positive_check":
            for decision, n in group[~group.confirmed].verifier_decision.value_counts().items():
                summary.append({"check": f"positive_check_verifier_said_{decision}", "n": int(n), "confirmed": "", "confirmed_pct": ""})
    report = REPORTS / f"{PREFIX}_audit.csv"
    pd.DataFrame(summary).to_csv(report, index=False)
    finish("audit-summarize", [DATA / "audit/key.csv", DATA / "audit/verifier.csv", DATA / "consensus.csv"], [result, report],
           {"audited": len(df), "confirmed": int(df.confirmed.sum())})
    print(pd.DataFrame(summary).to_string(index=False))


def components(frame: pd.DataFrame) -> dict[str, str]:
    """Group units that share a thread root, author hash or duplicate key (transitively)."""
    parent = {u: u for u in frame.unit_id}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for column in ("thread_root_id", "author_hash", "dup_key"):
        first: dict[str, str] = {}
        for unit_id, value in frame[["unit_id", column]].itertuples(index=False, name=None):
            if not value:
                continue
            if value in first:
                a, b = find(unit_id), find(first[value])
                if a != b:
                    parent[max(a, b)] = min(a, b)
            else:
                first[value] = unit_id
    return {u: find(u) for u in frame.unit_id}


def assign_stratified(frame: pd.DataFrame, ratios: dict[str, float], seed: int) -> tuple[dict[str, str], dict[str, str]]:
    """Assign whole leakage components to partitions, balancing every class (rare classes placed first)."""
    comp = components(frame)
    labels = dict(zip(frame.unit_id, frame.label))
    groups = defaultdict(list)
    for unit_id, g in comp.items():
        groups[g].append(unit_id)
    totals = Counter(labels.values())
    target = {p: {c: totals[c] * r for c in LABELS} for p, r in ratios.items()}
    rarity = {c: 1.0 / max(totals[c], 1) for c in LABELS}
    rng = np.random.default_rng(seed)
    keys = sorted(groups)
    rng.shuffle(keys)
    keys.sort(key=lambda k: (-sum(rarity[labels[u]] for u in groups[k]), -len(groups[k])))
    counts = {p: Counter() for p in ratios}
    result = {}
    for key in keys:
        add = Counter(labels[u] for u in groups[key])

        def cost(part: str) -> float:
            return sum(rarity[c] * ((counts[part][c] + add[c] - target[part][c]) ** 2 - (counts[part][c] - target[part][c]) ** 2)
                       for c in LABELS)

        part = min(ratios, key=lambda p: (cost(p), p))
        counts[part].update(add)
        for unit_id in groups[key]:
            result[unit_id] = part
    return result, comp


def select_labeled(labeled: pd.DataFrame, target: int, seed: int) -> pd.DataFrame:
    """Keep every positive unit; thin negatif and netral at random (same neg:neu ratio) down to `target` units."""
    positives = labeled[labeled.label == "positif"]
    others = labeled[labeled.label != "positif"]
    keep_total = target - len(positives)
    if keep_total < 0 or target > len(labeled):
        raise ValueError(f"Cannot select {target} units from {len(labeled)} labeled ({len(positives)} positive)")
    n_negative = int((others.label == "negatif").sum())
    keep_negative = round(keep_total * n_negative / len(others))
    keep = {"negatif": keep_negative, "netral": keep_total - keep_negative}
    rng = np.random.default_rng(seed)
    chosen = set(positives.unit_id)
    for label, k in keep.items():
        ids = np.array(sorted(others[others.label == label].unit_id))
        if k > len(ids):
            raise ValueError(f"Not enough {label} units: need {k}, have {len(ids)}")
        chosen |= {str(u) for u in rng.choice(ids, k, replace=False)}
    return labeled.assign(selected=labeled.unit_id.isin(chosen))


def stage_split() -> None:
    full, final = common.load_corpus()
    cons = pd.read_csv(DATA / "consensus.csv", dtype=str, keep_default_na=False)
    labeled = cons[cons.status == "labeled"][["unit_id", "batch", "label"]]
    target = round(LABELED_SHARE * len(final))
    chosen = select_labeled(labeled, target, SEED + 2)
    kept = chosen[chosen.selected]
    contested, audit_inputs = set(), []
    result_path = DATA / "audit/result.csv"
    if result_path.exists():
        res = pd.read_csv(result_path, dtype=str)
        contested = set(res[(res.kind == "positive_check") & (res.confirmed == "False")].unit_id)
        audit_inputs = [result_path]
    frame = kept.merge(full[["unit_id", "thread_root_id", "author_hash", "dup_key"]], on="unit_id", validate="one_to_one")
    part_of, comp = assign_stratified(frame, SPLIT_RATIOS, SEED + 3)
    rows = [{"unit_id": r.unit_id, "label": r.label, "batch": r.batch, "partition": part_of[r.unit_id],
             "component_id": comp[r.unit_id], "positive_contested": r.unit_id in contested} for r in frame.itertuples()]
    out = DATA / "split.csv"
    write_csv(out, rows, ("unit_id", "label", "batch", "partition", "component_id", "positive_contested"))
    df = pd.DataFrame(rows)
    table = df.groupby("partition").label.value_counts().unstack(fill_value=0).reindex(columns=list(LABELS), fill_value=0)
    table = table.reindex(list(SPLIT_RATIOS)).reset_index()
    table["total"] = table[list(LABELS)].sum(axis=1)
    before, after = labeled.label.value_counts(), kept.label.value_counts()
    selection = pd.DataFrame([{"label": c, "labeled": int(before.get(c, 0)), "used": int(after.get(c, 0))} for c in LABELS])
    selection.loc[len(selection)] = ["total", len(labeled), len(kept)]
    split_report, selection_report = REPORTS / f"{PREFIX}_split_counts.csv", REPORTS / f"{PREFIX}_selection.csv"
    table.to_csv(split_report, index=False)
    selection.to_csv(selection_report, index=False)
    finish("split", [DATA / "consensus.csv", common.FINAL, common.INTERIM] + audit_inputs,
           [out, split_report, selection_report],
           {"corpus": len(final), "labeled_before": len(labeled), "selected": len(df), "target": target,
            **{p: int((df.partition == p).sum()) for p in SPLIT_RATIOS}},
           {"seed_selection": SEED + 2, "seed_split": SEED + 3, "labeled_share": LABELED_SHARE, "split_ratios": SPLIT_RATIOS})
    print(selection.to_string(index=False))
    print(table.to_string(index=False))


STAGES = {"import": stage_import, "sample": stage_sample, "consensus": stage_consensus, "audit-prepare": stage_audit_prepare,
          "audit-summarize": stage_audit_summarize, "split": stage_split}

if __name__ == "__main__":
    STAGES[sys.argv[1]]()
