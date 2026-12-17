"""One comparison on the existing fictional data; select the cutoff on calibration only."""

import argparse
import json
import subprocess
from pathlib import Path

from semantic import DEFAULT_MODEL, MODEL_ID, MODEL_REVISION, Embedder, requires_duration_review


ROOT = Path(__file__).resolve().parent


def from_node(*args):
    return json.loads(subprocess.check_output(["node", *args], cwd=ROOT, text=True))


def score(rows, cutoff):
    counts = dict(
        requirements=len(rows), supported=0, unsupported=0, correctEvidence=0,
        wrongEvidence=0, missedSupported=0, unsupportedMatches=0, unsupportedAbstentions=0,
    )
    errors = []
    for sample, requirement, expected, index, similarity in rows:
        picked = index if similarity >= cutoff else None
        issue = None
        if expected is None:
            counts["unsupported"] += 1
            if picked is None:
                counts["unsupportedAbstentions"] += 1
            else:
                counts["unsupportedMatches"] += 1
                issue = "unsupported match"
        else:
            counts["supported"] += 1
            if picked == expected:
                counts["correctEvidence"] += 1
            elif picked is None:
                counts["missedSupported"] += 1
                issue = "missed evidence"
            else:
                counts["wrongEvidence"] += 1
                issue = "wrong evidence line"
        if issue:
            errors.append({"sample": sample, "requirement": requirement, "expectedLine": expected,
                           "returnedLine": picked, "topSimilarity": round(similarity, 6), "issue": issue})
    return counts, errors


def calibrate(rows, false_match_budget):
    # Each attainable operating point, including an abstain-all cutoff.
    cutoffs = {1.000001, *(x[-1] for x in rows)}
    feasible = []
    for cutoff in cutoffs:
        counts, _ = score(rows, cutoff)
        if counts["unsupportedMatches"] <= false_match_budget:
            feasible.append((counts["correctEvidence"], -counts["unsupportedMatches"],
                             -counts["wrongEvidence"], cutoff))
    return max(feasible)[-1]


def ranked_rows(embedder, data, split, *, screened=False):
    rows = []
    for sample in data:
        if sample["split"] != split:
            continue
        queries, expected_lines = zip(*sample["requirements"], strict=True)
        rank = embedder.rank_screened if screened else embedder.rank
        ranked = rank(sample["cv"], list(queries))
        rows.extend(
            (sample["id"], q, expected, index + 1 if index >= 0 else None, similarity)
            for q, expected, (index, similarity) in zip(queries, expected_lines, ranked, strict=True)
        )
    return rows


def empirical(emb, cases, baseline, *, screened):
    calibration = ranked_rows(emb, cases, "calibration", screened=screened)
    budget = baseline["calibration"]["unsupportedMatches"]
    cutoff = calibrate(calibration, budget)
    held_out = ranked_rows(emb, cases, "evaluation", screened=screened)
    cal_counts, _ = score(calibration, cutoff)
    eval_counts, errors = score(held_out, cutoff)
    for split, counts in [("calibration", cal_counts), ("evaluation", eval_counts)]:
        assert all(counts[k] == baseline[split][k] for k in ("requirements", "supported", "unsupported"))
    return {
        "calibration": {"cutoff": cutoff, "unsupportedMatchBudget": budget, "counts": cal_counts},
        "evaluation": {"counts": eval_counts, "errors": errors},
    }


def duration_audit(embedder, cases, screened):
    # Retrospective on previously seen evaluation rows, not fresh validation.
    rows = ranked_rows(embedder, cases, "evaluation", screened=True)
    guarded = [
        (sample, requirement, expected, None, -2.0)
        if requires_duration_review(requirement) else (sample, requirement, expected, index, similarity)
        for sample, requirement, expected, index, similarity in rows
    ]
    cutoff = screened["calibration"]["cutoff"]
    before, _ = score(rows, cutoff)
    after, _ = score(guarded, cutoff)
    return {
        "durationRows": sum(requires_duration_review(row[1]) for row in rows),
        "originalScreened": before,
        "guardedScreened": after,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL)
    args = parser.parse_args()
    cases = from_node("--input-type=module", "-e",
                      "import {cases} from './evaluation-cases.mjs'; console.log(JSON.stringify(cases));")
    baseline = from_node("evaluate-baseline.mjs")["counts"]
    embedder = Embedder(args.model_dir)
    screened = empirical(embedder, cases, baseline, screened=True)
    print(json.dumps({
        "model": MODEL_ID, "expectedRevision": MODEL_REVISION,
        "semanticRaw": empirical(embedder, cases, baseline, screened=False),
        "semanticScreened": screened,
        "retrospectiveDemoDurationAudit": duration_audit(embedder, cases, screened),
        "keyword": baseline,
    }, indent=2))


if __name__ == "__main__":
    main()
