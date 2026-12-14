from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

_PUNCT_RE = re.compile(r"[^\w\s'’ɓɗƙƴƁƊƘƳ]", re.UNICODE)
_SPACE_RE = re.compile(r"\s+")


@dataclass(slots=True)
class DialectScore:
    dialect: str
    samples: int
    wer: float
    cer: float


def normalize_text(text: str) -> str:
    """Lowercase and strip non-Hausa punctuation while preserving hooked letters & apostrophes."""
    cleaned = _PUNCT_RE.sub(" ", text.lower())
    return _SPACE_RE.sub(" ", cleaned).strip()


def levenshtein_distance(seq_a: list[str] | str, seq_b: list[str] | str) -> int:
    """Compute Levenshtein edit distance using O(min(m, n)) memory."""
    if len(seq_a) < len(seq_b):
        seq_a, seq_b = seq_b, seq_a
    if not seq_b:
        return len(seq_a)

    prev_row = list(range(len(seq_b) + 1))
    for i, item_a in enumerate(seq_a, start=1):
        curr_row = [i]
        for j, item_b in enumerate(seq_b, start=1):
            cost = 0 if item_a == item_b else 1
            curr_row.append(
                min(
                    curr_row[j - 1] + 1,
                    prev_row[j] + 1,
                    prev_row[j - 1] + cost,
                )
            )
        prev_row = curr_row
    return prev_row[-1]


def compute_wer_counts(reference: str, hypothesis: str) -> tuple[int, int]:
    ref_words = normalize_text(reference).split()
    hyp_words = normalize_text(hypothesis).split()
    if not ref_words:
        return (0 if not hyp_words else len(hyp_words)), 0
    return levenshtein_distance(ref_words, hyp_words), len(ref_words)


def compute_cer_counts(reference: str, hypothesis: str) -> tuple[int, int]:
    ref_chars = normalize_text(reference)
    hyp_chars = normalize_text(hypothesis)
    if not ref_chars:
        return (0 if not hyp_chars else len(hyp_chars)), 0
    return levenshtein_distance(ref_chars, hyp_chars), len(ref_chars)


def evaluate_manifest(manifest_path: str | Path) -> list[DialectScore]:
    """Read a JSONL manifest and calculate per-dialect + overall WER and CER."""
    path = Path(manifest_path)
    totals: dict[str, dict[str, int]] = defaultdict(
        lambda: {"samples": 0, "word_err": 0, "word_ref": 0, "char_err": 0, "char_ref": 0}
    )

    with path.open("r", encoding="utf-8") as handle:
        for line_num, raw_line in enumerate(handle, start=1):
            line = raw_line.strip()
            if not line:
                continue
            record = json.loads(line)
            if "reference" not in record or "hypothesis" not in record:
                raise ValueError(
                    f"Line {line_num} in {path} must contain 'reference' and 'hypothesis'"
                )
            dialect = str(record.get("dialect", "unknown")).lower()
            w_err, w_ref = compute_wer_counts(record["reference"], record["hypothesis"])
            c_err, c_ref = compute_cer_counts(record["reference"], record["hypothesis"])

            bucket = totals[dialect]
            bucket["samples"] += 1
            bucket["word_err"] += w_err
            bucket["word_ref"] += w_ref
            bucket["char_err"] += c_err
            bucket["char_ref"] += c_ref

    scores: list[DialectScore] = []
    overall = {"samples": 0, "word_err": 0, "word_ref": 0, "char_err": 0, "char_ref": 0}

    for dialect in sorted(totals.keys()):
        b = totals[dialect]
        wer = (b["word_err"] / b["word_ref"]) if b["word_ref"] > 0 else 0.0
        cer = (b["char_err"] / b["char_ref"]) if b["char_ref"] > 0 else 0.0
        scores.append(DialectScore(dialect=dialect, samples=b["samples"], wer=wer, cer=cer))
        for key in overall:
            overall[key] += b[key]

    if overall["samples"] > 0:
        overall_wer = (
            (overall["word_err"] / overall["word_ref"]) if overall["word_ref"] > 0 else 0.0
        )
        overall_cer = (
            (overall["char_err"] / overall["char_ref"]) if overall["char_ref"] > 0 else 0.0
        )
        scores.append(
            DialectScore(
                dialect="overall",
                samples=overall["samples"],
                wer=overall_wer,
                cer=overall_cer,
            )
        )

    return scores


def format_markdown_table(scores: list[DialectScore]) -> str:
    """Format dialect evaluation metrics as a Markdown benchmark table."""
    lines = [
        "| Dialect | Samples | WER (%) | CER (%) |",
        "|---|---:|---:|---:|",
    ]
    for item in scores:
        label = "**Overall**" if item.dialect == "overall" else item.dialect
        lines.append(
            f"| {label} | {item.samples} | {item.wer * 100:.2f}% | {item.cer * 100:.2f}% |"
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate Hausa/Engausa ASR predictions per dialect (WER & CER)."
    )
    parser.add_argument(
        "--manifest",
        required=True,
        help="Path to JSONL manifest with dialect, reference, and hypothesis fields",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Optional Markdown file path to write the benchmark table",
    )
    args = parser.parse_args()

    scores = evaluate_manifest(args.manifest)
    markdown = format_markdown_table(scores)
    print(markdown)
    if args.output:
        Path(args.output).write_text(markdown + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
