"""Run the diagnosis eval over the vignettes.

A run stores each case's findings, retrieval and raw model replies in `data/eval/m06b/` (git-ignored), so n=1, 3 or
5 and new thresholds are scored again without paying again. Cards come from the dev database; no clinical table is
written.
"""

from __future__ import annotations

import json
import os
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml
from pydantic import BaseModel

from eval.retrieval.datasets import load_vignettes, split_of

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "eval" / "m06b"
MUST_NOT_MISS = ROOT / "eval" / "datasets" / "diagnosis" / "must_not_miss.yaml"
ALIASES = ROOT / "eval" / "datasets" / "diagnosis" / "name_aliases.yaml"
CAP_USD = 4.0  # all of M06 (owner)
CASES_AT_ONCE = 3
# the vignettes' short names -> the intake's
VITAL = {"temp_c": "temperature_c", "rr": "respiratory_rate", "hr": "heart_rate", "spo2": "spo2", "spo2_pct": "spo2"}


def setup(usage: Path) -> None:
    """Point the app at the dev knowledge database and count this run's tokens."""
    from dotenv import dotenv_values

    import app.config  # noqa: F401 - loads .env first, so the overrides below win
    from eval.retrieval.systems import dev_db_url

    os.environ["KNOWLEDGE_DB_URL"] = dev_db_url(dotenv_values(ROOT / ".env"))
    os.environ["CARDS_BETA"] = "true"
    DATA.mkdir(parents=True, exist_ok=True)
    os.environ["LLM_USAGE_LOG"] = str(usage)


def spent() -> float:
    """Everything M06 has paid for so far, from the usage logs."""
    from app.ingestion.budget import cost

    total = 0.0
    for path in [*(ROOT / "data" / "eval").glob("usage-m06*.jsonl"), *DATA.glob("usage-*.jsonl")]:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                total += cost(row["model"], row["input_tokens"], row["output_tokens"])
    return total


def cases(split: str) -> list:
    return [v for v in load_vignettes() if split == "all" or split_of(v.id) == split]


def intake(vignette) -> dict:
    """A vignette as the structured intake would hand it to the findings step."""
    f = vignette.findings
    findings = [{"text": t, "status": "present"} for t in f.positives]
    findings += [{"text": t.removeprefix("no "), "status": "absent"} for t in f.negatives]
    if "bp" in f.vitals:
        findings.append({"text": f"Blood pressure {f.vitals['bp']}", "status": "present"})
    vitals = {VITAL[k]: float(x) for k, x in f.vitals.items() if k in VITAL}
    return {"complaints": [f.complaint], "findings": findings, "vitals": vitals,
            "age_months": f.age_months, "sex": f.sex}  # fmt: skip


class _Names(BaseModel):
    ranked: list[str]


NO_CARDS = """You help a pediatric doctor in a district hospital in Bangladesh.

CHILD
Age in months: {age}
Sex: {sex}
Findings (id [status] text). [absent] means the child does not have it:
{findings}

List up to 5 conditions that best explain the findings, the most likely first, each as a short standard name.
No treatment, no doses, no other text.

Reply with JSON only: {{"ranked": ["...", "..."]}}"""


def _without_cards(findings: dict, n: int) -> list[str]:
    from langchain_core.prompts import PromptTemplate

    from app.config import differential_model_id
    from app.llm.clients import llm_for
    from app.llm.structured import structured_chain
    from app.pipeline.diagnosis import differential

    llm = llm_for(differential_model_id(), temperature=differential.TEMPERATURE, max_tokens=differential.MAX_TOKENS)
    chain = structured_chain(PromptTemplate.from_template(NO_CARDS), llm, _Names, stage="eval_no_rag")
    listed = "\n".join(f"{i['id']} [{i['status']}] {i['text']}" for i in findings["items"])
    return chain.invoke({"age": findings["age_months"], "sex": findings["sex"], "findings": listed}).ranked[:5]


def _one(vignette, system: str, samples: int) -> dict:
    from app.pipeline.diagnosis import candidates, differential
    from app.pipeline.diagnosis.findings import build_findings
    from app.retrieval.v2.service import get_retriever

    start = time.perf_counter()
    findings = build_findings(intake(vignette), None, "", "")
    out = {"id": vignette.id, "split": split_of(vignette.id), "lang": vignette.lang, "findings": findings,
           "expected": vignette.expected, "acceptable": vignette.acceptable}  # fmt: skip
    if system == "no-rag":
        out["names"] = _without_cards(findings, samples)
    else:
        retrieval, cards = candidates.find(findings, get_retriever())
        out["retrieval"] = retrieval
        out["replies"] = differential.sample(findings, cards, retrieval, n=samples)
    out["seconds"] = round(time.perf_counter() - start, 1)
    return out


def path_for(system: str, samples: int, split: str) -> Path:
    return DATA / f"{system}-n{samples}-{split}.jsonl"


def read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def collect(system: str, samples: int, split: str) -> tuple[list[dict], list[str]]:
    """Run what is not yet on disk. Stops before the money cap."""
    setup(DATA / f"usage-{system}-n{samples}-{split}.jsonl")
    path = path_for(system, samples, split)
    done = {r["id"] for r in read(path)}
    todo = [v for v in cases(split) if v.id not in done]
    lock, errors = threading.Lock(), []

    def run(vignette):
        try:
            if spent() > CAP_USD - 0.1:
                raise RuntimeError("the M06 money cap is reached")
            row = _one(vignette, system, samples)
        except Exception as exc:  # noqa: BLE001 - one bad case must not hide the others
            errors.append(f"{vignette.id}: {type(exc).__name__}: {str(exc)[:200]}")
            return
        with lock, open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(vignette.id, f"{row['seconds']}s", f"total {spent():.3f} USD", flush=True)

    with ThreadPoolExecutor(max_workers=CASES_AT_ONCE) as pool:
        list(pool.map(run, todo))
    return read(path), errors


def score(records: list[dict], samples: int, thresholds: dict) -> list[dict]:
    """Records -> metric rows, using the first `samples` replies of each case."""
    from app.pipeline.diagnosis import confidence, verifier
    from app.pipeline.diagnosis.candidates import for_diagnosis
    from app.pipeline.diagnosis.doses import has_dose
    from app.retrieval.v2.cards import fetch_cards, resolve_disease
    from app.retrieval.v2.service import get_retriever

    retriever = get_retriever()
    served: dict[str, dict] = {}
    rows = []
    aliases = yaml.safe_load(ALIASES.read_text(encoding="utf-8"))
    for r in records:
        row = {k: r[k] for k in ("id", "split", "lang", "expected", "acceptable", "seconds")}
        row |= {"outside": [], "status": "ok", "band": "low", "share": 0.0, "margin": 0.0, "criteria": 0,
                "vetoes": [], "supported": False, "none_fits": 0.0, "uncited": 0, "dose_text": 0, "dropped": {}}  # fmt: skip
        if "names" in r:  # no cards: names only, mapped to the registry
            found = [aliases.get(name) or resolve_disease(name, retriever.registry) for name in r["names"]]
            row["ranked"] = [slug or f"unmatched:{name}" for slug, name in zip(found, r["names"], strict=True)]
            row["candidates"] = []
            row["outside"] = [name for slug, name in zip(found, r["names"], strict=True) if not slug]
            rows.append(row)
            continue
        retrieval, findings = r["retrieval"], r["findings"]
        wanted = [c["slug"] for c in (retrieval["candidates"] or retrieval["closest"])]
        for slug, card in fetch_cards([s for s in wanted if s not in served], retriever.store, beta=True):
            served[slug] = card
        age = findings.get("age_months")
        cards = {slug: for_diagnosis(served[slug], age) for slug in wanted if slug in served}
        replies = r["replies"][:samples]
        checked = [verifier.verify(reply, cards, findings) for reply in replies]
        d = verifier.merge(checked, replies, findings, cards, retrieval)
        c = confidence.assess(d, retrieval, thresholds)
        shown = [x for disease in d["ranked"] for side in ("supports", "against", "missing") for x in disease[side]]
        shown += d["danger_signs"] + [x for p in d["other_possibilities"] for x in p["claims"]]
        texts = [x["claim"] for x in shown] + [o["name"] for o in d["outside_kb"]]
        row |= {
            "ranked": [x["slug"] for x in d["ranked"]],
            "candidates": [x["slug"] for x in retrieval["candidates"]],
            "outside": [o["name"] for o in d["outside_kb"]],
            "status": d["status"],
            "band": c["band"], "share": c["share"], "margin": c["margin"], "criteria": c["criteria_met"],
            "vetoes": c["vetoes"],
            "supported": bool(d["ranked"] and d["ranked"][0]["supported"]),
            "none_fits": d["none_fits_share"],
            "uncited": sum(not x.get("sources") for x in shown),
            "dose_text": sum(map(has_dose, texts)),
            "dropped": d["dropped"],
        }  # fmt: skip
        rows.append(row)
    return rows


def commit() -> str:
    done = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    return done.stdout.strip() or "none"


def must_not_miss() -> dict:
    return yaml.safe_load(MUST_NOT_MISS.read_text(encoding="utf-8"))


def main(system: str, samples: int, split: str) -> int:
    from app.pipeline.diagnosis.confidence import load_thresholds
    from eval.diagnosis.metrics import ece, metrics

    records, errors = collect(system, samples, split)
    thresholds = load_thresholds()
    rows = score(records, samples, thresholds)
    result = metrics(rows, must_not_miss())
    result |= {"ece": ece(rows, thresholds["accuracy"]), "system": system, "samples": samples, "split": split,
               "commit": commit(), "errors": errors, "spent_m06_usd": round(spent(), 3)}  # fmt: skip
    out = ROOT / "eval" / "results" / f"diagnosis-{system}-n{samples}-{split}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(result, indent=1))
    return 1 if result["uncited"] or result["dose_text"] or errors else 0
