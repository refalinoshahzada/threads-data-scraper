"""TK3 stage 05: topic model of all 3,413 units (annotated and predicted together).

Run: python analysis/05_topics_v1.py run
  BERTopic (multilingual sentence embeddings + UMAP + HDBSCAN + c-TF-IDF) over min_topic_size x n_neighbors x 3 seeds;
  NPMI coherence, diversity, outlier share and seed stability for every configuration; one configuration chosen by a
  fixed rule; final topic of every unit, topic sizes and weekly shares.

Topic names and policy aspects (a coarser grouping of topics) come from analysis/topic_names_v1.json, set after
reading terms and representative units.
Per-unit files stay under data/analysis/; reports hold aggregates and topic terms only.
"""
from __future__ import annotations

import itertools
import json
import os
import sys
from pathlib import Path

try:
    import torch  # noqa: F401
except (ImportError, OSError):
    pass

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics import adjusted_rand_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tk3_charts as charts  # noqa: E402
import tk3_common as common  # noqa: E402

VERSION = "1.0"
ROOT = common.ROOT
DATA = ROOT / "data/analysis/05_topics_v1"
REPORTS = ROOT / "reports"
FIGURE = REPORTS / "figures/tk3_05_topic_prevalence.svg"
PREFIX = "tk3_05_topics_v1"
MODELS = ROOT / "analysis/ml_models.json"
SEED = 20261201
GRID = {"min_topic_size": (15, 25, 40, 60, 80), "n_neighbors": (10, 15), "seeds": (SEED, SEED + 1, SEED + 2)}
UMAP = {"n_components": 5, "min_dist": 0.0, "metric": "cosine"}
HDBSCAN = {"min_samples": 10}
TOP_N = 15
NPMI_TOP = 10
RULE = {"topics_min": 5, "topics_max": 20, "outlier_max": 0.40}
DEFAULT_HF_HOME = Path("D:/# Download/tk3_ml/hf_home")
NAMES = ROOT / "analysis/topic_names_v1.json"
HELPERS = [Path(common.__file__), Path(charts.__file__), MODELS, common.STOPWORDS, NAMES]


def manifest_path() -> Path:
    """Manifest path of this stage."""
    return ROOT / "metadata/analysis_05_topics_v1_run_manifest.json"


def stopwords() -> list[str]:
    """Load the Indonesian stopword list."""
    return [w.strip() for w in common.STOPWORDS.read_text(encoding="utf-8").splitlines() if w.strip() and not w.startswith("#")]


def count_vectorizer(min_df: int = 3) -> CountVectorizer:
    """Word counter with stopwords and a minimum document frequency."""
    return CountVectorizer(stop_words=stopwords(), min_df=min_df, token_pattern=r"(?u)\b[^\W\d_]{3,}\b")


def embed(texts: list[str]) -> np.ndarray:
    """Sentence embeddings of the texts."""
    os.environ.setdefault("HF_HOME", str(DEFAULT_HF_HOME))
    os.environ["HF_HUB_OFFLINE"] = "1"
    from sentence_transformers import SentenceTransformer
    spec = json.loads(MODELS.read_text(encoding="utf-8"))["embedding"]
    model = SentenceTransformer(spec["id"], revision=spec["revision"], device="cuda" if torch.cuda.is_available() else "cpu")
    return model.encode(texts, batch_size=64, normalize_embeddings=True, show_progress_bar=False)


def npmi_coherence(topic_terms: list[list[str]], doc_term: "np.ndarray", vocab: dict[str, int]) -> float:
    """Mean NPMI over pairs of each topic's top terms, from binary document co-occurrence."""
    n = doc_term.shape[0]
    scores = []
    for terms in topic_terms:
        ids = [vocab[t] for t in terms[:NPMI_TOP] if t in vocab]
        values = []
        for a, b in itertools.combinations(ids, 2):
            pa, pb = doc_term[:, a].sum() / n, doc_term[:, b].sum() / n
            pab = (doc_term[:, a] & doc_term[:, b]).sum() / n
            values.append(-1.0 if pab == 0 else (np.log(pab / (pa * pb)) / -np.log(pab) if pab < 1 else 1.0))
        if values:
            scores.append(float(np.mean(values)))
    return float(np.mean(scores)) if scores else float("nan")


def diversity(topic_terms: list[list[str]]) -> float:
    """Share of distinct words among the top terms of all topics."""
    words = [t for terms in topic_terms for t in terms[:NPMI_TOP]]
    return len(set(words)) / len(words) if words else float("nan")


def fit_bertopic(docs: list[str], embeddings: np.ndarray, min_topic_size: int, n_neighbors: int, seed: int):
    """Fit one BERTopic model; returns topics, probabilities and top terms."""
    from bertopic import BERTopic
    from hdbscan import HDBSCAN as Hdb
    from umap import UMAP as Umap
    model = BERTopic(embedding_model=None, umap_model=Umap(n_neighbors=n_neighbors, random_state=seed, **UMAP),
                     hdbscan_model=Hdb(min_cluster_size=min_topic_size, cluster_selection_method="eom", **HDBSCAN),
                     vectorizer_model=count_vectorizer(min_df=1), top_n_words=TOP_N, calculate_probabilities=False, verbose=False)
    topics, probs = model.fit_transform(docs, embeddings)
    terms = {t: [w for w, _ in model.get_topic(t)] for t in sorted(set(topics)) if t != -1}
    return np.array(topics), np.asarray(probs), terms


def choose(table: pd.DataFrame) -> tuple[int, int]:
    """Pick the configuration by the fixed rule: all seeds eligible, then highest NPMI, then diversity."""
    run_ok = (table.n_topics >= RULE["topics_min"]) & (table.n_topics <= RULE["topics_max"]) & (table.outlier_share <= RULE["outlier_max"])
    eligible = table.assign(ok=run_ok).groupby(["min_topic_size", "n_neighbors"]).ok.all()
    avg = table.groupby(["min_topic_size", "n_neighbors"]).mean(numeric_only=True)
    pool = avg[eligible.reindex(avg.index)]
    if pool.empty:
        raise ValueError("No configuration satisfies the selection rule")
    best = pool.sort_values(["npmi", "diversity"], ascending=False).iloc[0]
    return int(best.name[0]), int(best.name[1])


def stage_run() -> None:
    """Run the configuration grid, choose by the fixed rule, write topics and reports."""
    _, final = common.load_corpus()
    docs = final.text_model.tolist()
    vec = count_vectorizer()
    doc_term = (vec.fit_transform(docs) > 0).toarray()
    vocab = vec.vocabulary_
    embeddings = embed(docs)
    rows, labelings = [], {}
    for mts, nn in itertools.product(GRID["min_topic_size"], GRID["n_neighbors"]):
        for seed in GRID["seeds"]:
            topics, _, terms = fit_bertopic(docs, embeddings, mts, nn, seed)
            labelings[(mts, nn, seed)] = topics
            term_lists = list(terms.values())
            rows.append({"min_topic_size": mts, "n_neighbors": nn, "seed": seed, "n_topics": len(terms),
                         "outlier_share": round(float((topics == -1).mean()), 4),
                         "npmi": round(npmi_coherence(term_lists, doc_term, vocab), 4), "diversity": round(diversity(term_lists), 4)})
            print(rows[-1], flush=True)
    table = pd.DataFrame(rows)
    stability = []
    for mts, nn in itertools.product(GRID["min_topic_size"], GRID["n_neighbors"]):
        runs = [labelings[(mts, nn, s)] for s in GRID["seeds"]]
        stability.append(np.mean([adjusted_rand_score(a, b) for a, b in itertools.combinations(runs, 2)]))
    summary = table.groupby(["min_topic_size", "n_neighbors"]).mean(numeric_only=True).drop(columns="seed").round(4).reset_index()
    summary["seed_stability_ari"] = np.round(stability, 4)
    mts, nn = choose(table)
    topics, probs, terms = fit_bertopic(docs, embeddings, mts, nn, SEED)
    unit = pd.DataFrame({"unit_id": final.unit_id, "topic": topics, "prob": np.round(probs, 4)})
    DATA.mkdir(parents=True, exist_ok=True)
    topics_path = DATA / "topics.csv"
    unit.to_csv(topics_path, index=False)
    names = json.loads(NAMES.read_text(encoding="utf-8"))
    if names["chosen"] != {"min_topic_size": mts, "n_neighbors": nn, "seed": SEED}:
        raise ValueError("topic_names_v1.json was written for a different configuration; re-read the topics and rename")
    name_of = {int(k): v for k, v in names["names"].items()}
    size = pd.Series(topics).value_counts()
    topic_table = pd.DataFrame([{"topic": t, "name": name_of[t], "aspect": names["aspects"][str(t)], "n": int(size[t]), "share": round(size[t] / len(topics), 4),
                                 "top_terms": " ".join(terms[t]) if t != -1 else "(outlier)"}
                                for t in sorted(size.index, key=lambda t: (t == -1, -size[t]))])
    week = pd.to_datetime(final.created_at_wib, utc=True).dt.tz_convert("Asia/Jakarta").dt.strftime("%G-W%V").rename("week")
    counts = pd.crosstab(week, unit.topic.map(name_of))
    weekly = counts.div(counts.sum(axis=1), axis=0).round(4).assign(n=counts.sum(axis=1)).reset_index()
    paths = {"grid": REPORTS / f"{PREFIX}_bertopic_grid.csv", "summary": REPORTS / f"{PREFIX}_bertopic_summary.csv",
             "topics": REPORTS / f"{PREFIX}_topics.csv", "weekly": REPORTS / f"{PREFIX}_weekly_share.csv"}
    table.to_csv(paths["grid"], index=False)
    summary.to_csv(paths["summary"], index=False)
    topic_table.to_csv(paths["topics"], index=False)
    weekly.to_csv(paths["weekly"], index=False)
    charts.hbar_svg(FIGURE, "Prevalensi topik (% dari 3.413 unit)", topic_table.name.tolist(), (100 * topic_table.share).round(1).tolist(),
                    note=f"BERTopic, min_topic_size {mts}; outlier dilaporkan apa adanya")
    common.write_manifest(manifest_path(), Path(__file__), HELPERS, [common.FINAL, common.INTERIM],
                          {"version": VERSION, "stage": "run", "grid": GRID, "umap": UMAP, "hdbscan": HDBSCAN,
                           "selection_rule": RULE, "chosen": {"min_topic_size": mts, "n_neighbors": nn, "seed": SEED}},
                          [topics_path, *paths.values(), FIGURE], {"corpus": len(final), "topics": len(terms), "outliers": int(size.get(-1, 0))})
    print(summary.to_string(index=False))
    print(f"chosen: min_topic_size={mts} n_neighbors={nn}")
    print(topic_table.drop(columns="top_terms").to_string(index=False))


STAGES = {"run": stage_run}

if __name__ == "__main__":
    STAGES[sys.argv[1]]()
