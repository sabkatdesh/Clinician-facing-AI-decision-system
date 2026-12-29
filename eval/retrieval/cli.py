"""`python -m eval.run retrieval | validate-datasets | apply-anchors`. Reads the dev project only."""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

from app.cards.registry import load_registry
from app.ingestion.budget import CostMeter
from app.ingestion.run import DATA_ROOT, ROOT
from eval.embedders import CachedEmbedder
from eval.judge import calibrate, prompts
from eval.judge.run import judged, write_calibration
from eval.retrieval import datasets as ds
from eval.retrieval import metrics as m
from eval.retrieval import report, systems
from eval.retrieval.runner import evaluate, proportion
from eval.retrieval.truth import Library, apply_anchors, validate

RESULTS = Path(__file__).resolve().parents[1] / "results"
LEDGER = DATA_ROOT.parent / "eval" / "cost.jsonl"
CAP_USD = 3.0  # owner's cap for M05
JUDGE_DATA = DATA_ROOT.parent / "eval" / "judge"
EMBEDDINGS = DATA_ROOT.parent / "eval" / "embeddings.jsonl"


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def validate_datasets() -> int:
    problems = validate(Library())
    print("\n".join(problems) or "the eval set has no problems")
    return 1 if problems else 0


def anchor(slugs: list[str]) -> int:
    library = Library()
    problems = [p for slug in slugs or sorted(ds.load_facts()) for p in apply_anchors(slug, library)]
    print("\n".join(problems) or "anchored")
    return 1 if problems else 0


def latency_probe(make_system, queries: list, vignettes: list, n: int = 12) -> dict:
    """Real end-to-end times, uncached and paced so the embedding quota does not add waits."""
    from app.knowledge.embeddings import batch_embedder

    system = make_system(batch_embedder())
    times = {"find_disease": [], "context": []}
    for kind, calls in (
        ("find_disease", [lambda v=v: system.candidates(v.findings) for v in vignettes[:n]]),
        ("context", [lambda q=q: system.context(q.disease, q.text) for q in queries[:n]]),
    ):
        for call in calls:
            time.sleep(8)
            start = time.perf_counter()
            call()
            times[kind].append((time.perf_counter() - start) * 1000)
    return {
        f"latency_{kind}_p{p}_ms": {"value": m.percentile(values, p), "n": len(values)}
        for kind, values in times.items()
        for p in (50, 95)
    }


def judge_calibration() -> int:
    found = calibrate.disagreement(JUDGE_DATA / "claims.jsonl", ds.DATASETS / "judge" / "labels.yaml")
    if found is None:
        print("no doctor's labels yet: the judge stays uncalibrated")
        return 1
    wrong, total = found
    trusted = wrong / total <= calibrate.MAX_DISAGREEMENT
    print(f"disagreement {wrong}/{total} = {wrong / total:.1%}: judge {'trusted' if trusted else 'untrusted'}")
    return 0 if trusted else 1


def _dev_store():
    import app.config  # noqa: F401  (loads .env)
    from app.knowledge.store import KnowledgeStore
    from app.pipeline.checkpoint import build_pool

    return KnowledgeStore(build_pool(systems.dev_db_url(os.environ)))


def reranker(meter: CostMeter):
    """The pinned rerank model, with every call counted against the cap."""
    from app.config import llm_settings, rerank_model_id
    from app.ingestion.bedrock import converser, make_client
    from app.retrieval.v2.llm import MAX_TOKENS

    converse = converser(make_client(llm_settings() | {"max_attempts": 12}), meter)
    return lambda system, text: converse(rerank_model_id(), system, text, MAX_TOKENS)


def citation_validity(store, library: Library, slugs: list[str]) -> dict:
    """Share of served card citations whose page belongs to the cited section in the parsed source."""
    pages = {
        (source, *place): library.library.section(source, key).labels for (source, key), place in library.places.items()
    }
    rows = [r for slug in slugs for r in store.citation_rows(slug, beta=True)]
    good = sum(r["page"] in pages.get((r["source"], r["path"], r["ordinal"]), ()) for r in rows)
    return proportion(good, len(rows))


def retrieval(
    system_name: str, audience: str = "product", weights: tuple[float, float] = (1.0, 0.5), judge: int = 0
) -> int:
    from app.config import rerank_model_id  # importing app.config loads .env
    from app.knowledge.embeddings import batch_embedder, card_embedder

    library = Library()
    if problems := validate(library):
        print("\n".join(problems))
        return 1
    facts, queries, vignettes = ds.load_facts(), ds.load_queries(), ds.load_vignettes()
    store = _dev_store()
    stored = store.card_hashes()
    if stale := [slug for slug, file in facts.items() if stored.get(slug) != file.card_hash]:
        print(f"the database holds another version of these cards: {', '.join(stale)}")
        return 1
    embedder = CachedEmbedder(batch_embedder(), EMBEDDINGS)
    registry = load_registry()
    meter = CostMeter(LEDGER, CAP_USD)
    spent = meter.spent()
    config = {"embedding_model": embedder.model_id, "diseases_with_facts": len(facts)}
    if system_name == "baseline":

        def make_system(embedder, index=None):
            return systems.Baseline(store, embedder)

        config |= {"limit": 15, "candidates": 50}
    else:
        from app.retrieval.v2.rerank import PROMPT_VERSION
        from app.retrieval.v2.service import Retriever

        complete = reranker(meter)
        cards = CachedEmbedder(card_embedder(patient=True, meter=meter), EMBEDDINGS)

        def make_system(embedder, index=None):
            index = index or card_embedder(patient=True, meter=meter)
            retriever = Retriever(store, embedder, complete, registry, beta=True, weights=weights, index_embedder=index)
            return systems.V2(retriever, audience)

        config |= {
            "rerank_model": rerank_model_id(),
            "rerank_prompt": PROMPT_VERSION,
            "weights_vector_words": list(weights),
            "pool": Retriever.pool,
            "cards": "ai_checked",
            "card_index_model": cards.model_id,
        }
    system = make_system(embedder, cards if system_name != "baseline" else None)
    characters = sum(len(q.text) for q in queries) + 2 * sum(len(str(v.findings)) for v in vignettes)
    ticket = meter.reserve(embedder.model_id, characters + 200 * len(facts), 0)
    names = {d.slug: d.name for d in registry}
    metrics, misses, sent = evaluate(system, facts, queries, vignettes, library.places, names)
    meter.record(ticket, sent, 0)
    # the latency in `metrics` includes cache hits and throttle waits: replace it with the probe
    metrics = {k: v for k, v in metrics.items() if not k.startswith("latency_")}
    metrics |= latency_probe(make_system, queries, vignettes)
    config["embedding_cache_hits"] = embedder.hits
    if system_name != "baseline":
        metrics["citation_validity"] = citation_validity(store, library, sorted(facts))

    folder = ds.DATASETS / "retrieval"
    if judge:
        judged_metrics, rows = judged(system, facts, queries, reranker(meter), judge)
        metrics |= {f"{name}_uncalibrated": value for name, value in judged_metrics.items()}
        config |= {"judge_model": rerank_model_id(), "judge_prompt": prompts.PROMPT_VERSION, "judged_queries": judge}
        print(f"calibration sheet: {write_calibration(rows, JUDGE_DATA)} statements in {JUDGE_DATA}")
    datasets = {
        name: {"version": 1, "hash": ds.folder_hash(path), "status": "draft, not approved by a doctor"}
        for name, path in (
            ("facts", ds.DATASETS / "facts"),
            ("queries", folder / "queries"),
            ("vignettes", folder / "vignettes"),
        )
    }
    result = {
        "suite": "retrieval",
        "system": system.name,
        "commit": _git("rev-parse", "--short", "HEAD"),
        "dirty": bool(_git("status", "--porcelain")),
        "datasets": datasets,
        "config": config,
        "metrics": metrics,
        "misses": misses,
        "cost_usd_run": round(meter.spent() - spent, 4),
        "cost_usd_total": round(meter.spent(), 4),
    }
    path = report.write(result, RESULTS)
    if system.name == "baseline":
        (RESULTS / "retrieval-baseline.txt").write_text(path.name + "\n", encoding="utf-8", newline="\n")
    print(path.with_suffix(".md").read_text(encoding="utf-8"))
    return 1 if report.hard_zero_failures(result) else 0
