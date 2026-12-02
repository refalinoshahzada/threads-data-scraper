"""TK3 stage 03: labeled data for the sentiment model = 25% of the corpus, annotated by three AI personas.

Run: python analysis/03_annotation_v1.py sample    # the 1,411 units to annotate, without labels
     python analysis/03_annotation_v1.py run       # votes -> consensus -> 25% sample -> split

Flow (docs/tk3_annotation.md): units are drawn (sample) -> three AI annotators (literal, contextual, skeptical) label
them with docs/annotation_guide.md outside this script -> run turns the votes into the training data:
  1. consensus   label = decision of at least 2 of 3 personas that is not sisihkan; the rest is set aside
  2. quality     Fleiss / pairwise kappa, set-aside rate, persona drift, and a blind re-read of every positive
  3. 25% sample  keep every positive, thin negatif and netral at random down to 25% of the corpus
  4. split       train / validation / test (70/15/15), whole thread/author/duplicate groups, stratified by class
Round 1 (votes/*_anno_*) predates this pipeline: its units are known only from the vote files. Round 2 is drawn from
the unread units with a fixed seed. `sample` writes both rounds, in annotation order, to sample/units.csv (what the
annotators saw: no frame, part or label). The original vote files are never edited.

Votes are AI judgements, never human ground truth. Reports hold aggregates only; per-unit files stay under data/.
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
VOTES = DATA / "votes"
REPORTS = ROOT / "reports"
PREFIX = "tk3_03_annotation_v1"
GUIDE = ROOT / "docs/annotation_guide.md"
UNITS = DATA / "sample/units.csv"
MANIFEST = ROOT / "metadata/analysis_03_annotation_v1_run_manifest.json"
SAMPLE_MANIFEST = ROOT / "metadata/analysis_03_annotation_v1_sample_manifest.json"
GUIDE_VERSION = "tk3_v2"
AGENTS = ("literal", "contextual", "skeptical")
ROUNDS = {"batch1": "anno", "batch2": "b2"}
DECISIONS = ("positif", "negatif", "netral", "sisihkan")
LABELS = ("positif", "negatif", "netral")
ASIDE = ("di_luar_sasaran", "konteks_kurang", "arah_tak_terputuskan")
CUES = ("eksplisit", "implisit_konteks", "sarkasme_jelas", "informatif", "pertanyaan", "kutipan")
VOTE_FIELDS = ("unit_id", "agent_id", "guide_version", "sample_version", "decision", "set_aside_reason",
               "evidence_cue", "reason")
BLIND_FIELDS = ("unit_id", "unit_type", "text", "parent_text", "root_text", "context_status")
STANCE_CUE = re.compile(r"\b(?:setuju|dukung|mendukung|bagus|baik|tepat|penting|investasi|lanjut|lanjutkan|teruskan"
                        r"|perlu|wajar|layak|manfaat|apresiasi|mantap|alhamdulillah)\b")
UNIFORM_N = 150
SEED = 20261201
LABELED_SHARE = 0.25
SPLIT_RATIOS = {"train": 0.70, "validation": 0.15, "test": 0.15}
GATES = {"fleiss_min": 0.70, "pairwise_min": 0.60, "aside_min": 0.05, "aside_max": 0.20, "persona_aside_ratio_max": 2.0}
HELPERS = [Path(common.__file__), GUIDE]


def write_csv(path: Path, rows: list[dict], fields: tuple[str, ...]) -> None:
    """Write rows to a fully quoted UTF-8 CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(rows)


def read_rows(path: Path) -> list[dict]:
    """Read a CSV into a list of dicts."""
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def validate_votes(rows: list[dict], agent: str, version: str, name: str) -> None:
    """Check column names, identity and allowed values of vote rows."""
    for r in rows:
        if tuple(r) != VOTE_FIELDS:
            raise ValueError(f"{name}: columns differ")
        if r["agent_id"] != agent or r["guide_version"] != GUIDE_VERSION or r["sample_version"] != version:
            raise ValueError(f"{name}: vote identity differs")
        if r["decision"] not in DECISIONS:
            raise ValueError(f"{name}: invalid decision")
        if (r["decision"] == "sisihkan") != (r["set_aside_reason"] in ASIDE):
            raise ValueError(f"{name}: set_aside_reason must be valid iff sisihkan")
        if r["decision"] != "sisihkan" and r["evidence_cue"] not in CUES:
            raise ValueError(f"{name}: invalid evidence_cue")
        if len(r["reason"].strip()) < 3:
            raise ValueError(f"{name}: reason missing")


def read_agent_votes(paths: list[Path], agent: str, version: str) -> list[dict]:
    """Read and validate all vote files of one agent; unit ids must be unique."""
    rows = [r for path in paths for r in read_rows(path)]
    validate_votes(rows, agent, version, f"{agent}/{version}")
    ids = [r["unit_id"] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{agent}/{version}: duplicate unit_id")
    return rows


def vote_files(agent: str, version: str) -> list[Path]:
    """Vote files of one agent and round, in part order."""
    paths = sorted(VOTES.glob(f"{agent}_{version}_*.csv"))
    if not paths:
        raise FileNotFoundError(f"No vote files for {agent}/{version} in {VOTES}")
    return paths


def votes_by_unit(per_agent: dict[str, list[dict]]) -> tuple[list[str], dict[str, dict[str, dict]]]:
    """Unit order (identical for every persona) and votes[agent][unit_id]."""
    order = [r["unit_id"] for r in per_agent[AGENTS[0]]]
    for agent in AGENTS:
        if [r["unit_id"] for r in per_agent[agent]] != order:
            raise ValueError(f"{agent}: unit order differs from the other personas")
    return order, {a: {r["unit_id"]: r for r in rows} for a, rows in per_agent.items()}


def round_votes(version: str, in_corpus: set[str]) -> tuple[list[str], dict[str, dict[str, dict]], list[Path]]:
    """Votes of one round restricted to corpus units: (unit order, votes[agent][unit], files)."""
    paths = {a: vote_files(a, version) for a in AGENTS}
    per_agent = {a: [r for r in read_agent_votes(p, a, version) if r["unit_id"] in in_corpus] for a, p in paths.items()}
    order, by_unit = votes_by_unit(per_agent)
    return order, by_unit, [p for ps in paths.values() for p in ps]


def draw_round2(full: pd.DataFrame, final: pd.DataFrame, round1: list[str]) -> tuple[list[tuple[str, str]], int]:
    """Round 2 in annotation order as (unit_id, frame): 150 simple random unread units plus every unread unit with a
    support cue word; also returns the size of the unread pool."""
    unread = sorted(set(final.unit_id) - set(round1))
    rng = np.random.default_rng(SEED)
    uniform = [str(u) for u in rng.choice(np.array(unread), UNIFORM_N, replace=False)]
    text = full.set_index("unit_id").text_clean.str.lower()
    cue = [u for u in unread if u not in set(uniform) and STANCE_CUE.search(text[u])]
    drawn = [(u, "uniform_random") for u in uniform] + [(u, "support_cue") for u in cue]
    return [drawn[i] for i in rng.permutation(len(drawn))], len(unread)


def load_votes(full: pd.DataFrame, final: pd.DataFrame) -> tuple[list[str], dict, dict[str, str], dict[str, str], list[Path]]:
    """Votes of both rounds: (order, votes[agent][unit], round_of, frame_of, files); round 2 must follow the seeded draw."""
    in_corpus = set(final.unit_id)
    order, votes, round_of, frame_of, files = [], {a: {} for a in AGENTS}, {}, {}, []
    for name, version in ROUNDS.items():
        ids, by_unit, paths = round_votes(version, in_corpus)
        if name == "batch2":
            drawn, _ = draw_round2(full, final, order)
            if ids != [u for u, _ in drawn]:
                raise ValueError("Round-2 votes do not follow the seeded round-2 draw")
            frame_of.update(dict(drawn))
        else:
            frame_of.update({u: "round1_purposive" for u in ids})
        order += ids
        round_of.update({u: name for u in ids})
        for agent in AGENTS:
            votes[agent].update(by_unit[agent])
        files += paths
    if len(order) != len(set(order)):
        raise ValueError("A unit appears in both rounds")
    return order, votes, round_of, frame_of, files


def decide(votes: list[dict]) -> tuple[str, str, int, str]:
    """(status, label, agreeing_votes, set_aside_reason): a label needs >= 2 of 3 votes and must not be 'sisihkan'."""
    (top, count), = Counter(v["decision"] for v in votes).most_common(1)
    if count >= 2 and top != "sisihkan":
        return "labeled", top, count, ""
    reasons = Counter(v["set_aside_reason"] for v in votes if v["decision"] == "sisihkan")
    if count >= 2:
        return "set_aside", "", count, sorted(reasons.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    return "set_aside", "", count, "tanpa_mayoritas"


def fleiss_kappa(rows: list[list[str]]) -> float:
    """Fleiss kappa over the four decisions."""
    table = np.array([[r.count(c) for c in DECISIONS] for r in rows], dtype=float)
    n = table.sum(axis=1)[0]
    p_j = table.sum(axis=0) / table.sum()
    p_i = ((table ** 2).sum(axis=1) - n) / (n * (n - 1))
    pe = (p_j ** 2).sum()
    return float((p_i.mean() - pe) / (1 - pe)) if pe < 1 else 1.0


def cohen_kappa(a: list[str], b: list[str]) -> float:
    """Cohen kappa between two raters."""
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in set(a) | set(b))
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def gate_rows(name: str, units: list[str], votes: dict, consensus: dict[str, tuple]) -> list[dict]:
    """Quality gates for one group of units: kappa, set-aside rate, agent drift."""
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


def audit_table(consensus: pd.DataFrame, verifier: list[dict]) -> pd.DataFrame:
    """Blind re-read: every consensus positive plus 30 random non-positive 2-of-3 labels, one separate reader."""
    validate_votes(verifier, "verifier", "audit", "verifier")
    cons = consensus[consensus.status == "labeled"].set_index("unit_id")
    positives = set(cons.index[cons.label == "positif"])
    ids = [r["unit_id"] for r in verifier]
    if not positives <= set(ids) or not set(ids) <= set(cons.index):
        raise ValueError("The re-read set must contain every consensus positive and only labeled units")
    if any(cons.loc[u, "agreeing_votes"] != 2 for u in ids if u not in positives):
        raise ValueError("Non-positive re-read units must be 2-of-3 labels")
    return pd.DataFrame([{"unit_id": r["unit_id"], "kind": "positive_check" if r["unit_id"] in positives else "random_2of3_check",
                          "consensus_label": cons.loc[r["unit_id"], "label"], "verifier_decision": r["decision"],
                          "confirmed": r["decision"] == cons.loc[r["unit_id"], "label"]} for r in verifier])


def audit_summary(audit: pd.DataFrame) -> pd.DataFrame:
    """Confirmation rates of the blind re-read."""
    rows = []
    for kind, group in audit.groupby("kind"):
        rows.append({"check": kind, "n": len(group), "confirmed": int(group.confirmed.sum()),
                     "confirmed_pct": round(100 * group.confirmed.mean(), 1)})
        if kind == "positive_check":
            for decision, n in group[~group.confirmed].verifier_decision.value_counts().items():
                rows.append({"check": f"positive_check_verifier_said_{decision}", "n": int(n), "confirmed": "", "confirmed_pct": ""})
    return pd.DataFrame(rows)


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


def unit_view(full: pd.DataFrame) -> dict[str, dict]:
    """What an annotator sees: own text plus parent and root text when those units are in the dataset."""
    text = dict(zip(full.unit_id, full.text_raw))
    views = {}
    for row in full.itertuples(index=False):
        parent = text.get(row.parent_id, "") if row.parent_id else ""
        root = text.get(row.thread_root_id, "") if row.thread_root_id and row.thread_root_id != row.unit_id else ""
        views[row.unit_id] = {"unit_id": row.unit_id, "unit_type": row.unit_type, "text": row.text_raw, "parent_text": parent,
                              "root_text": root, "context_status": "available" if parent or root or row.unit_type == "post" else "missing"}
    return views


def sample() -> None:
    """Write the 1,411 annotated units without labels, in annotation order (round 1, then round 2)."""
    full, final = common.load_corpus()
    ids1, _, vote_paths = round_votes(ROUNDS["batch1"], set(final.unit_id))
    drawn, pool = draw_round2(full, final, ids1)
    views = unit_view(full)
    write_csv(UNITS, [views[u] for u in ids1 + [u for u, _ in drawn]], BLIND_FIELDS)
    frames = Counter(f for _, f in drawn)
    report = REPORTS / f"{PREFIX}_sampling_frames.csv"
    pd.DataFrame([{"frame": "unread_pool", "n": pool}, {"frame": "uniform_random", "n": frames["uniform_random"]},
                  {"frame": "support_cue", "n": frames["support_cue"]}, {"frame": "round2_total", "n": len(drawn)}]).to_csv(report, index=False)
    common.write_manifest(SAMPLE_MANIFEST, Path(__file__), HELPERS, vote_paths + [common.FINAL, common.INTERIM],
                          {"version": VERSION, "seed": SEED, "uniform_n": UNIFORM_N, "stance_cue_regex": STANCE_CUE.pattern},
                          [UNITS, report], {"round1": len(ids1), "round2": len(drawn), "total": len(ids1) + len(drawn), "unread_pool": pool})
    print(f"{len(ids1) + len(drawn)} units (round 1 {len(ids1)}, round 2 {len(drawn)}) -> {UNITS}")


def run() -> None:
    """Build consensus, quality reports, the 25% sample and the split."""
    full, final = common.load_corpus()
    order, votes, round_of, frame_of, files = load_votes(full, final)
    consensus = {u: decide([votes[a][u] for a in AGENTS]) for u in order}
    cons = pd.DataFrame([{"unit_id": u, "batch": round_of[u], "frame": frame_of[u], "status": s, "label": label, "agreeing_votes": n,
                          "set_aside_reason": reason, **{a: votes[a][u]["decision"] for a in AGENTS}}
                         for u, (s, label, n, reason) in consensus.items()])
    cons_path = DATA / "consensus.csv"
    write_csv(cons_path, cons.to_dict("records"), tuple(cons.columns))

    gates = pd.DataFrame([row for name, units in (("batch1", [u for u in order if round_of[u] == "batch1"]),
                                                  ("batch2", [u for u in order if round_of[u] == "batch2"]), ("all", order))
                          for row in gate_rows(name, units, votes, consensus)])
    audit = audit_table(cons, read_rows(VOTES / "verifier.csv"))
    contested = set(audit[(audit.kind == "positive_check") & ~audit.confirmed].unit_id)

    labeled = cons[cons.status == "labeled"][["unit_id", "batch", "label"]]
    target = round(LABELED_SHARE * len(final))
    kept = select_labeled(labeled, target, SEED + 2).query("selected")
    frame = kept.merge(full[["unit_id", "thread_root_id", "author_hash", "dup_key"]], on="unit_id", validate="one_to_one")
    part_of, comp = assign_stratified(frame, SPLIT_RATIOS, SEED + 3)
    split = pd.DataFrame([{"unit_id": r.unit_id, "label": r.label, "batch": r.batch, "partition": part_of[r.unit_id],
                           "component_id": comp[r.unit_id], "positive_contested": r.unit_id in contested}
                          for r in frame.itertuples()])
    split_path = DATA / "split.csv"
    write_csv(split_path, split.to_dict("records"), tuple(split.columns))

    by_part = split.groupby("partition").label.value_counts().unstack(fill_value=0).reindex(columns=list(LABELS), fill_value=0)
    counts = pd.DataFrame({"consensus": labeled.label.value_counts(), "used": split.label.value_counts(),
                           **{p: by_part.loc[p] for p in SPLIT_RATIOS}}).reindex(list(LABELS)).fillna(0).astype(int)
    counts.loc["total"] = counts.sum()
    reasons = cons[cons.status == "set_aside"].set_aside_reason.value_counts().rename_axis("set_aside_reason").reset_index(name="n")
    reports = {name: REPORTS / f"{PREFIX}_{name}.csv" for name in ("quality_gates", "label_counts", "set_aside_reasons", "audit")}
    gates.to_csv(reports["quality_gates"], index=False)
    counts.rename_axis("label").reset_index().to_csv(reports["label_counts"], index=False)
    reasons.to_csv(reports["set_aside_reasons"], index=False)
    audit_summary(audit).to_csv(reports["audit"], index=False)

    verifier = VOTES / "verifier.csv"
    common.write_manifest(
        MANIFEST, Path(__file__), HELPERS, files + [verifier, common.FINAL, common.INTERIM],
        {"version": VERSION, "guide_version": GUIDE_VERSION, "gates": GATES, "seed_selection": SEED + 2, "seed_split": SEED + 3,
         "labeled_share": LABELED_SHARE, "split_ratios": SPLIT_RATIOS},
        [cons_path, split_path, *reports.values()],
        {"units_read": len(cons), "labeled": len(labeled), "set_aside": len(cons) - len(labeled), "corpus": len(final),
         "selected": len(split), "target": target, **{p: int((split.partition == p).sum()) for p in SPLIT_RATIOS}})
    print(gates[gates.group == "all"].to_string(index=False))
    print(audit_summary(audit).to_string(index=False))
    print(counts.to_string())


if __name__ == "__main__":
    actions = {"sample": sample, "run": run}
    if sys.argv[1:2] not in [[name] for name in actions]:
        sys.exit(__doc__)
    actions[sys.argv[1]]()
