"""Run the eval set through one system and turn what it retrieved into numbers."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from eval.retrieval import datasets as ds
from eval.retrieval import metrics as m
from eval.retrieval.systems import Found, tokens, vignette_query


def proportion(hits: int, n: int) -> dict:
    if not n:
        return {"value": None, "n": 0}
    return {"value": hits / n, "n": n, "ci": list(m.wilson(hits, n))}


def mean(values: list[float]) -> dict:
    if not values:
        return {"value": None, "n": 0}
    return {"value": sum(values) / len(values), "n": len(values), "ci": list(m.bootstrap(values))}


def evaluate(
    system: Any,
    facts: Mapping[str, ds.FactFile],
    queries: list[ds.Query],
    vignettes: list[ds.Vignette],
    sections: Mapping[tuple[str, str], tuple[str, int]],
    names: Mapping[str, str],
) -> tuple[dict, dict, dict]:
    """(metrics, missed ids, estimated embedding tokens). Fact metrics cover the diseases that have facts."""
    metrics, misses, latency, sent = {}, {}, [], 0

    def timed(found: Found, text: str) -> Found:
        nonlocal sent, served
        sent += tokens(text)
        served += m.unlicensed(found.items)  # every call counts, whichever metric uses it
        latency.append(sum(found.timings_ms.values()))
        return found

    cases, before, served, outside, inside = [], [], 0, [], []
    for vignette in vignettes:
        found = timed(system.candidates(vignette.findings), vignette_query(vignette.findings))
        if vignette.expected is None:
            outside.append(found.abstained)
        else:
            wanted = {vignette.expected, *vignette.acceptable}
            inside.append(found.abstained)
            cases.append((vignette.id, wanted, found.ranked))
            if found.before_rerank:
                before.append((wanted, found.before_rerank))
    for split, chosen in (("", cases), ("_test", [c for c in cases if ds.split_of(c[0]) == "test"])):
        for k in (1, 3, 5, 8):
            metrics[f"candidate_recall_at_{k}{split}"] = proportion(*m.recall_at_k([c[1:] for c in chosen], k))
    if before:
        for k in (1, 3, 8):
            metrics[f"hybrid_only_recall_at_{k}"] = proportion(*m.recall_at_k(before, k))
    metrics["candidate_mrr"] = {"value": m.mrr([c[1:] for c in cases]), "n": len(cases)}
    misses["candidate_recall_at_8"] = [i for i, wanted, ranked in cases if not wanted & set(ranked[:8])]
    metrics["abstention_outside_kb"] = proportion(sum(outside), len(outside))
    metrics["abstention_inside_kb"] = proportion(sum(inside), len(inside))

    refs = {fact.id: ds.section_refs(fact, sections) for file in facts.values() for fact in file.facts}
    totals: dict[str, list[str]] = {
        k: [] for k in ("all", "dose", "all_miss", "dose_miss", "shipped_miss", "shipped_dose_miss")
    }
    noise_values, sections_noise, fidelity = [], [], [0, 0]
    lenient, lenient_dose, delivered = [0, 0], [0, 0], [0, 0]
    context_tokens, has_card = [], False
    for slug, file in facts.items():
        relevant = set().union(*(refs[f.id] for f in file.facts))
        items = []
        for query in (q for q in queries if q.disease == slug):
            found = timed(system.context(slug, query.text), query.text)
            items += found.items
            context_tokens.append(sum(i.tokens for i in found.items))
            bad, total = m.noise(found.items, slug, relevant)
            if total:
                noise_values.append(bad / total)
                only = [i for i in found.items if i.kind == "section"]
                bad, total = m.noise(only, slug, relevant)
                if total:
                    sections_noise.append(bad / total)
        shipped = timed(system.shipped(names[slug]), names[slug]).items
        if any(i.kind == "card" for i in items):
            has_card = True
            got, of = m.card_fidelity(file.facts, {f.id: refs[f.id] for f in file.facts}, items, slug)
            fidelity = [fidelity[0] + got, fidelity[1] + of]
        card_units = {unit for i in items if i.kind == "card" and i.slug == slug for unit in i.units}
        for fact in file.facts:
            found_numbers = m.present(
                fact, refs[fact.id], items, slug, m.contains_numbers if fact.values else m.contains_value
            )
            for count in (lenient, lenient_dose) if fact.is_dose else (lenient,):
                count[0] += found_numbers
                count[1] += 1
            if has_card and fact.anchors.card:
                delivered[0] += bool(card_units & set(fact.anchors.card))
                delivered[1] += 1
            totals["all"].append(fact.id)
            if fact.is_dose:
                totals["dose"].append(fact.id)
            for found_items, key, dose_key in (
                (items, "all_miss", "dose_miss"),
                (shipped, "shipped_miss", "shipped_dose_miss"),
            ):
                if not m.present(fact, refs[fact.id], found_items, slug):
                    totals[key].append(fact.id)
                    if fact.is_dose:
                        totals[dose_key].append(fact.id)

    everything, doses = len(totals["all"]), len(totals["dose"])
    for name, miss, n in (
        ("fact_recall", "all_miss", everything),
        ("dose_recall", "dose_miss", doses),
        ("fact_recall_as_shipped", "shipped_miss", everything),
        ("dose_recall_as_shipped", "shipped_dose_miss", doses),
    ):
        metrics[name] = proportion(n - len(totals[miss]), n)
        misses[name] = totals[miss]
    metrics["fact_recall_numbers_only"] = proportion(*lenient)
    metrics["dose_recall_numbers_only"] = proportion(*lenient_dose)
    if delivered[1]:
        metrics["anchored_claim_delivery"] = proportion(*delivered)
    all_facts = [f for file in facts.values() for f in file.facts]
    metrics["card_coverage"] = proportion(sum(bool(f.anchors.card) for f in all_facts), len(all_facts))
    if has_card:
        metrics["card_fidelity"] = proportion(*fidelity)
    metrics["context_tokens"] = mean(context_tokens)
    metrics["noise_ratio"] = mean(noise_values)
    metrics["noise_ratio_sections_only"] = mean(sections_noise)
    metrics["unlicensed_served"] = {"value": served, "n": len(latency)}
    for q in (50, 95):
        metrics[f"latency_p{q}_ms"] = {"value": m.percentile(latency, q), "n": len(latency)}
    return metrics, misses, sent
