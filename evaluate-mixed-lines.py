"""Evaluate the frozen demo on fictional CV lines with mixed positive/negative clauses."""

import argparse
import json
import subprocess
from collections import Counter
from pathlib import Path

from semantic import DEFAULT_MODEL, MODEL_REVISION, Embedder, present
from server import THRESHOLD


ROOT = Path(__file__).resolve().parent

# The integer is the one-based source line that supports the requirement; None
# means no line supports it. These examples were not used to choose the cutoff.
CASES = [
    ("m01", "mixed", ["Built production SQL reports but am still learning Docker.",
                      "Scheduled product demos and recorded feedback."], [("SQL", 1), ("Docker", None)]),
    ("m02", "mixed", ["Built data dashboards in Tableau, not in Power BI.",
                      "Maintained an inventory of desk equipment."], [("Data visualization", 1), ("Power BI", None)]),
    ("m03", "mixed", ["Used Git to review pull requests without access to Kubernetes.",
                      "Recorded supplier invoices."], [("Git", 1), ("Kubernetes", None)]),
    ("m04", "mixed", ["Not only did I deploy AWS Lambda; I documented the release steps.",
                      "Booked training rooms for the team."], [("AWS Lambda", 1), ("Terraform", None)]),
    ("m05", "mixed", ["Currently learning React; built and shipped a Vue application for a client.",
                      "Coordinated shipment pickups."], [("Vue", 1), ("React", None)]),
    ("m06", "mixed", ["Never ran Redis in production, but designed PostgreSQL schemas for a live service.",
                      "Kept a diary of editorial deadlines."], [("Relational schema design", 1), ("Redis", None)]),
    ("m07", "mixed", ["Used pytest to catch regressions and watched a Cypress tutorial.",
                      "Presented the project budget to the team."], [("pytest", 1), ("Cypress", None)]),
    ("m08", "mixed", ["Attended a webinar on Azure; independently deployed a Flask API to an on-premises server.",
                      "Updated the training schedule."], [("Flask", 1), ("Azure", None)]),
    ("c01", "control", ["Built a React component library for the customer portal.",
                        "Took notes at weekly planning meetings."], [("React", 1), ("Svelte", None)]),
    ("c02", "control", ["Wrote automated pytest regression checks for the billing API.",
                        "Delivered sprint notes to stakeholders."], [("Automated regression testing", 1), ("Selenium", None)]),
    ("c03", "control", ["Created a Tableau dashboard for monthly orders.",
                        "Reconciled invoices with the finance team."], [("Data visualization", 1), ("Kafka", None)]),
    ("c04", "control", ["Used Docker to package the reporting service.",
                        "Conducted user interviews with returning customers."], [("Docker", 1), ("Kubernetes", None)]),
]


def classify(row, expected_text, positive_status):
    if row["status"] != positive_status:
        return "unclear excerpt" if row["evidence"] else "withheld"
    if expected_text is None:
        return "unsupported match"
    return "correct source" if row["evidence"] == expected_text else "wrong source"


def audit(model):
    code = """
        import { readFileSync } from 'node:fs';
        import { compare, compareForDemo } from './match.mjs';
        const items = JSON.parse(readFileSync(0, 'utf8'));
        process.stdout.write(JSON.stringify(items.map(([cv, req]) => [compare(cv, req), compareForDemo(cv, req)])));
    """
    queries = [("\n".join(cv), "\n".join(q for q, _ in req)) for _, _, cv, req in CASES]
    keyword = json.loads(subprocess.check_output(
        ["node", "--input-type=module", "-e", code], input=json.dumps(queries), cwd=ROOT, text=True,
    ))
    rows = []
    summary = {}
    for (sample, category, cv, labels), (base_rows, demo_rows) in zip(CASES, keyword, strict=True):
        requirements = [q for q, _ in labels]
        semantic_rows = present(cv, requirements, model.rank_screened(cv, requirements), THRESHOLD)
        for (q, expected), base, demo, sm in zip(labels, base_rows, demo_rows, semantic_rows, strict=True):
            if any(row["requirement"] != q for row in (base, demo, sm)):
                raise ValueError(f"Mismatched requirement in {sample}")
            if expected is not None and not 1 <= expected <= len(cv):
                raise ValueError(f"Invalid source label in {sample}")
            expected_text = None if expected is None else cv[expected - 1]
            source = "supported" if expected is not None else "unsupported"
            outcomes = {
                "keyword baseline": classify(base, expected_text, "Exact mention — verify context"),
                "keyword demo": classify(demo, expected_text, "Exact mention — verify context"),
                "screened MiniLM": classify(sm, expected_text, "Possible evidence — verify context"),
            }
            bucket = summary.setdefault(category, {}).setdefault(source, {m: Counter() for m in outcomes})
            for method, outcome in outcomes.items():
                bucket[method][outcome] += 1
            rows.append({"sample": sample, "category": category, "requirement": q,
                         "expectedSource": expected, "outcomes": outcomes})
    return {"modelRevision": MODEL_REVISION, "cutoff": THRESHOLD, "summary": summary, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--summary-only", action="store_true")
    args = parser.parse_args()
    result = audit(Embedder(args.model_dir))
    if args.summary_only:
        del result["rows"]
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
