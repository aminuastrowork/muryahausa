from pathlib import Path

from evaluate import compute_cer_counts, compute_wer_counts, evaluate_manifest, format_markdown_table


def test_wer_and_cer_exact_and_substitution() -> None:
    w_err, w_ref = compute_wer_counts("Ina kwana, ya aiki?", "Ina kwana ya aiki")
    assert w_err == 0
    assert w_ref == 4

    c_err, c_ref = compute_cer_counts("Ina kwana", "Ina kwana")
    assert c_err == 0
    assert c_ref == 9


def test_evaluate_manifest_and_markdown_table() -> None:
    sample_path = Path(__file__).resolve().parent.parent / "sample_manifest.jsonl"
    scores = evaluate_manifest(sample_path)
    dialects = [s.dialect for s in scores]
    assert "kano" in dialects
    assert "engausa" in dialects
    assert dialects[-1] == "overall"

    table = format_markdown_table(scores)
    assert "| Dialect | Samples | WER (%) | CER (%) |" in table
    assert "| **Overall** | 5 |" in table
