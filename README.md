# CV Evidence Mapper

This local prototype helps a student compare CV lines against requirements they select from a job posting. It shows the original line for review. It does not assign a candidate score, verify qualifications or make hiring decisions.

## Try it locally

For the keyword baseline, run `python3.12 server.py --keyword-only --port 3850` in this folder and open `http://127.0.0.1:3850/`. Select **Load fictional example**, choose **Keywords only**, then click **Compare**. No third-party Python packages are required. Use Python 3.12 for the tests too; the system `python3` on some Macs is older. Only demo assets are served; the CV and requirements stay in the browser.

For the optional semantic mode, use Python 3.12 and the packages in `requirements.txt`. Use a verified local copy of [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) at revision `c9745ed1d9f207416be6d2e6f8de32d1f16199bf`. Set up the checkpoint from the official model card if it is not already cached. The runtime requires safetensors and does not download anything or execute custom model code.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/hf download sentence-transformers/all-MiniLM-L6-v2 \
  --revision c9745ed1d9f207416be6d2e6f8de32d1f16199bf \
  --include config.json tokenizer.json tokenizer_config.json special_tokens_map.json vocab.txt model.safetensors \
  --local-dir ./minilm-local
.venv/bin/python server.py --model-dir ./minilm-local
```

Open `http://127.0.0.1:3851/`, load the fictional example, choose **Compare side by side**, then click **Compare**. **Show only differences** keeps rows with a changed excerpt or review category. The two methods also run independently. If the model is unavailable, the side-by-side action keeps the keyword results and explains the fallback. Use fictional inputs for the demo. CV text goes only to this loopback server during a semantic comparison, and the server does not store it or log it.

The download command runs once, before opening the demo. It fetches only public model files from the pinned official repository. If the exact checkpoint is already cached locally, skip the download and run `.venv/bin/python server.py`. On Windows, use `py -3.12` and `.venv\Scripts\` instead of `python3.12` and `.venv/bin/`; the package was verified on macOS arm64.

## Reproduce the experiment

```sh
node --test match.test.mjs view-model.test.mjs
node evaluate-baseline.mjs
.venv/bin/python -m unittest test_semantic test_integration
.venv/bin/python evaluate-semantic.py --model-dir /path/to/local/checkpoint
.venv/bin/python evaluate-duration.py --model-dir /path/to/local/checkpoint
.venv/bin/python evaluate-mixed-lines.py --model-dir /path/to/local/checkpoint
```

Four fictional pairs determine each model's cutoff; eight different pairs evaluate it. Both methods use the same evidence labels. Raw MiniLM can meet the calibration false-match budget only by abstaining on every held-out requirement. A screened variant first excludes lines with common negation or learning-only cues. On the held-out pairs, it returned 18/24 correct source lines and 5/16 unsupported matches. The keyword baseline returned 11/24 and 3/16, respectively.

The integration tests use a temporary loopback server and a deterministic stand-in for MiniLM. They verify that the page and keyword module are served, that the semantic endpoint returns the original excerpt or withholds it when appropriate, and that the keyword-only server explains why semantic mode is unavailable. These tests do not measure model accuracy or render the page in a browser.

The screened model finds more evidence but can confuse a related technology, a class project and real use, or ignore the duration in a requirement. The screen can also hide a valid clause in a mixed sentence. These results come from deliberately designed fictional examples. Do not interpret the cutoff as a probability or use the demo for candidate screening.

The browser demo withholds excerpts for common English duration phrases, such as "three years" and "6-month," and explicit date ranges such as "since 2022." It does not calculate duration. In a separate fictional stress test at the original cutoff, the guard routed all 10 targeted requirements to manual review: five unsupported MiniLM matches were suppressed, but five genuinely supporting lines were also withheld. Outputs stayed the same on all 16 non-temporal controls, including one unsupported MiniLM match. The calendar cases revealed the date-format gap and were reused after the fix, so this is a regression check, not independent validation. The original experiment still reports the unmodified methods for reproducibility.

The mixed-line audit uses 24 separate fictional requirements: 16 with mixed clauses and 8 controls. On the mixed examples, screened MiniLM withheld excerpts for all eight supported and all eight unsupported requirements. Two unsupported tutorial/webinar mentions that the frozen exact-phrase baseline had called exact now appear as `Unclear` in the live keyword demo; the same guard demoted two useful excerpts. Controls were unchanged. The demo preserves the full original line, and `Unclear` is not positive evidence. This is a targeted regression using the same cases after the change, not proof that the tool understands clauses or generalizes to real CVs.

The `evaluation/` JSON files are outputs from the final rerun on Python 3.12.14, Apple arm64, Torch 2.9.1, Transformers 4.57.6 and Safetensors 0.8.0. Different platforms can have small floating-point differences. Model weights and the virtual environment are not part of the source bundle.

Run `python verify.py` in the activated Python 3.12 environment to run the test suites and compare all four experiments with the saved JSON files. Pass `--model-dir ./minilm-local` if the checkpoint is not in the default cache. The comparison checks all 24 mixed-line records, not just summary totals.
