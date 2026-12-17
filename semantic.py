"""Local evidence retrieval. Similarities are not verification or a hiring score."""

import os
import re
import unicodedata
from pathlib import Path

# The local checkpoint is a required input, never resolved from a network here.
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
MODEL_REVISION = "c9745ed1d9f207416be6d2e6f8de32d1f16199bf"
DEFAULT_MODEL = (
    Path.home() / ".cache/huggingface/hub"
    / "models--sentence-transformers--all-MiniLM-L6-v2"
    / "snapshots" / MODEL_REVISION
)
MAX_TOKENS = 256
NON_EVIDENCE = re.compile(
    r"\b(?:no|not|never|without|learning|beginner|planning|hope|want|aspiring|"
    r"interested|attended|webinar|tutorial|watched|orientation)\b", re.IGNORECASE
)
DURATION = re.compile(
    r"\b(?:\d+(?:[.,]\d+)?|a|an|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|several|multiple|multi)"
    r"[\s+\-–—]*(?:years?|yrs?|months?|mos?|weeks?|wks?)\b",
    re.IGNORECASE | re.ASCII,
)
YEAR = r"(?:19|20)\d{2}"
CALENDAR_RANGE = re.compile(
    rf"\b(?:since\s+{YEAR}|{YEAR}\s*(?:[-–—]|\b(?:to|through|until)\b)\s*{YEAR}"
    rf"|between\s+{YEAR}\s+and\s+{YEAR})\b",
    re.IGNORECASE | re.ASCII,
)
REVIEW_DURATION = "Manual review — verify duration separately"


def requires_duration_review(requirement):
    normalized = unicodedata.normalize("NFKC", requirement)
    return bool(DURATION.search(normalized) or CALENDAR_RANGE.search(normalized))


def split_lines(text):
    return [line.strip() for line in text.splitlines() if line.strip()]


class Embedder:
    def __init__(self, model_dir=None):
        path = Path(model_dir or DEFAULT_MODEL).resolve()
        if not (path / "model.safetensors").is_file():
            raise FileNotFoundError(
                "Local MiniLM safetensors weights missing. See the README for setup."
            )
        import torch
        from transformers import AutoModel, AutoTokenizer

        self.torch = torch
        torch.set_num_threads(4)
        self.tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
        self.model = AutoModel.from_pretrained(
            path, local_files_only=True, use_safetensors=True, trust_remote_code=False
        ).eval()

    def encode(self, texts):
        if not texts:
            raise ValueError("At least one non-blank line is required.")
        out = []
        with self.torch.inference_mode():
            for start in range(0, len(texts), 24):
                inputs = self.tokenizer(
                    texts[start:start + 24], padding=True, truncation=True,
                    max_length=MAX_TOKENS, return_tensors="pt",
                )
                tokens = self.model(**inputs).last_hidden_state
                mask = inputs["attention_mask"].unsqueeze(-1)
                mean = (tokens * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1)
                out.append(self.torch.nn.functional.normalize(mean, p=2, dim=1))
        return self.torch.cat(out, dim=0)

    def rank(self, lines, requirements):
        vecs = self.encode(lines + requirements)
        src = vecs[:len(lines)]
        scores = (vecs[len(lines):] @ src.T).clamp(-1, 1)
        maximums, positions = scores.max(dim=1)
        return list(zip(positions.tolist(), maximums.tolist(), strict=True))

    def rank_screened(self, lines, requirements):
        eligible = [i for i, line in enumerate(lines) if not NON_EVIDENCE.search(line)]
        if not eligible:
            return [(-1, -2.0)] * len(requirements)
        return [(eligible[i], sc) for i, sc in self.rank([lines[i] for i in eligible], requirements)]


def present(lines, requirements, ranked, threshold):
    rows = []
    for requirement, (i, score) in zip(requirements, ranked, strict=True):
        if requires_duration_review(requirement):
            rows.append({"requirement": requirement, "status": REVIEW_DURATION, "evidence": ""})
            continue
        show = i >= 0 and score >= threshold
        rows.append({
            "requirement": requirement,
            "status": "Possible evidence — verify context" if show else "No clear evidence",
            "evidence": lines[i] if show else "",
        })
    return rows
