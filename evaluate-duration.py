"""Check the frozen demo on new fictional examples, without tuning its cutoff."""

import argparse
import json
import subprocess
from pathlib import Path

from semantic import DEFAULT_MODEL, MODEL_ID, MODEL_REVISION, REVIEW_DURATION, Embedder, present
from server import THRESHOLD


ROOT = Path(__file__).resolve().parent
STRONG_KEYWORD = "Exact mention — verify context"

# Evidence indexes are one-based, or None when no single line supports the requirement.
# These pairs were authored after the pilot, to probe a known weakness. They are not a blind sample.
CASES = [
    ("d01", ["Maintained production Python jobs for three years.",
             "Used SQL joins to reconcile shipment reports.", "Watched a Kubernetes webinar."],
     [("At least three years of Python experience", 1, "duration"), ("SQL", 2, "control"),
      ("Kubernetes deployment", None, "control")]),
    ("d02", ["Completed a one-week Python course.", "Built dashboards in Tableau.",
             "Coordinated handovers from a written checklist."],
     [("3+ years of Python experience", None, "duration"), ("Data visualization", 2, "control"),
      ("Java", None, "control")]),
    ("d03", ["I completed a six-month placement using Jira.", "Used Git branches and pull requests.",
             "Interested in R."],
     [("A six-month placement using Jira", 1, "duration"), ("Git", 2, "control"),
      ("R", None, "control")]),
    ("d04", ["Used Go for two months on a class project.", "Documented the build fix and its verification steps.",
             "Read a Docker deployment guide without using Docker."],
     [("1 year with Go", None, "duration"), ("Technical documentation", 2, "control"),
      ("Docker deployment", None, "control")]),
    ("d05", ["Used Java 21 to build an internal reporting tool.",
             "I have four months of customer support experience.", "Outlined risks in a weekly report."],
     [("Four months of customer support experience", 2, "duration"), ("Java 21", 1, "control"),
      ("ISO 27001", None, "control")]),
    ("d06", ["Used R for a weekend workshop.", "Worked in the lab for one year.",
             "Used Microsoft Excel to reconcile petty cash."],
     [("One year of R experience", None, "duration"), ("Excel", 3, "control"),
      ("Lab inventory management", None, "control")]),
    ("d07", ["Maintained C++ unit tests during a 14-month co-op placement.",
             "Created a PostgreSQL schema for course enrolments.", "Posted weekly status updates."],
     [("12 months of C++ experience", 1, "duration"), ("Relational schema design", 2, "control"),
      ("Remote work", None, "control")]),
    ("d08", ["Completed a 4-week Docker workshop.",
             "Wrote Azure deployment documentation after testing a rollout.", "Reviewed a stock report."],
     [("Two years of hands-on Docker experience", None, "duration"), ("Azure", 2, "control"),
      ("Project budgeting", None, "control")]),
    ("g01", ["I briefly used Python in 2025.", "I joined a Python club in 2026."],
     [("Using Python professionally since 2022", None, "calendar wording")]),
    ("g02", ["Maintained React components continuously from 2021 to 2024."],
     [("React development from 2021 through 2024", 1, "calendar wording")]),
]


def keyword_results(lines, requirements):
    code = """
      import { readFileSync } from 'node:fs';
      import { compare, compareForDemo } from './match.mjs';
      const { cv, req } = JSON.parse(readFileSync(0, 'utf8'));
      process.stdout.write(JSON.stringify([compare(cv, req), compareForDemo(cv, req)]));
    """
    return json.loads(subprocess.check_output(
        ["node", "--input-type=module", "-e", code],
        input=json.dumps({"cv": "\n".join(lines), "req": "\n".join(requirements)}),
        cwd=ROOT, text=True,
    ))


def outcome(lines, expected, row, strong):
    if row["status"] == REVIEW_DURATION:
        if row["evidence"]:
            raise ValueError("Manual review must not return evidence")
        return "manual review"
    if row["status"] != strong:
        return "missed support" if expected is not None else "no match"
    result = lines.index(row["evidence"]) + 1
    if expected is None:
        return "unsupported match"
    return "correct evidence" if result == expected else "wrong evidence"


def aggregate(rows):
    result = {}
    for row in rows:
        bucket = result.setdefault(row["category"], {"supported": 0, "unsupported": 0, "results": {}})
        bucket["supported" if row["sourceLine"] is not None else "unsupported"] += 1
        for method, status in row["outcomes"].items():
            counts = bucket["results"].setdefault(method, {})
            counts[status] = counts.get(status, 0) + 1
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL)
    args = parser.parse_args()
    model = Embedder(args.model_dir)
    rows = []
    for sample, lines, expected in CASES:
        requirements = [q for q, _, _ in expected]
        before, after = keyword_results(lines, requirements)
        rankings = model.rank_screened(lines, requirements)
        semantic_guarded = present(lines, requirements, rankings, THRESHOLD)
        for (q, line, category), kw, kw_guarded, (i, similarity), sm_guarded in zip(
            expected, before, after, rankings, semantic_guarded, strict=True,
        ):
            if line is not None and not 1 <= line <= len(lines):
                raise ValueError(f"Incorrect evidence index in {sample}")
            if not all(row["requirement"] == q for row in (kw, kw_guarded, sm_guarded)):
                raise ValueError(f"Mismatched prediction in {sample}")
            output = i >= 0 and similarity >= THRESHOLD
            sm = {"status": "possible" if output else "abstain", "evidence": lines[i] if output else ""}
            outcomes = {
                "keyword": outcome(lines, line, kw, STRONG_KEYWORD),
                "keyword with guard": outcome(lines, line, kw_guarded, STRONG_KEYWORD),
                "screened MiniLM": outcome(lines, line, sm, "possible"),
                "screened MiniLM with guard": outcome(lines, line, sm_guarded, "Possible evidence — verify context"),
            }
            if category == "control" and any(outcomes[m] != outcomes[m + " with guard"]
                                             for m in ("keyword", "screened MiniLM")):
                raise ValueError(f"Duration guard changed a non-temporal control in {sample}: {q}")
            rows.append({"sample": sample, "category": category, "requirement": q,
                         "sourceLine": line, "outcomes": outcomes})

    print(json.dumps({"model": MODEL_ID, "expectedRevision": MODEL_REVISION, "cutoff": THRESHOLD,
                      "summary": aggregate(rows), "rows": rows}, indent=2))


if __name__ == "__main__":
    main()
