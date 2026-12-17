"""Run both test suites and reproduce the four evaluation files offline."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from math import isclose

ROOT = Path(__file__).resolve().parent


def compare(actual, expected, path):
    if isinstance(expected, dict) and isinstance(actual, dict) and actual.keys() == expected.keys():
        for key in expected:
            compare(actual[key], expected[key], f"{path}.{key}")
    elif isinstance(expected, list) and isinstance(actual, list) and len(actual) == len(expected):
        for i, item in enumerate(expected):
            compare(actual[i], item, f"{path}[{i}]")
    elif type(expected) is float and type(actual) is float and isclose(actual, expected, abs_tol=1e-6):
        return
    elif type(actual) is not type(expected) or actual != expected:
        raise SystemExit(f"Result differs at {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path)
    model = parser.parse_args().model_dir
    options = ["--model-dir", str(model.resolve())] if model else []
    os.environ["HF_HUB_OFFLINE"] = "1"
    subprocess.run(["node", "--test", "match.test.mjs", "view-model.test.mjs"], cwd=ROOT, check=True)
    subprocess.run([sys.executable, "-m", "unittest", "test_semantic", "test_integration"], cwd=ROOT, check=True)
    for name in ("baseline", "semantic", "duration", "mixed-lines"):
        command = ["node", "evaluate-baseline.mjs"] if name == "baseline" else [
            sys.executable, f"evaluate-{name}.py", *options
        ]
        result = json.loads(subprocess.check_output(command, cwd=ROOT))
        reference = json.loads((ROOT / "evaluation" / f"{name}.json").read_text(encoding="utf-8"))
        compare(result, reference, name)
        print(f"{name}: verified", flush=True)
