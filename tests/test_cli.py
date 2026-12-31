"""Tests for wavediff.cli."""

import json
import os
import sys
import pytest

from wavediff.cli import main

FIXTURES_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "wavediff", "fixtures"
)

BASELINE_SIG = os.path.join(FIXTURES_DIR, "baseline_signals.csv")
CANDIDATE_SIG = os.path.join(FIXTURES_DIR, "candidate_signals.csv")
BASELINE_XML = os.path.join(FIXTURES_DIR, "baseline_junit.xml")
CANDIDATE_XML = os.path.join(FIXTURES_DIR, "candidate_junit.xml")


def _base_args(output_dir):
    return [
        "--baseline-signals", BASELINE_SIG,
        "--candidate-signals", CANDIDATE_SIG,
        "--baseline-junit", BASELINE_XML,
        "--candidate-junit", CANDIDATE_XML,
        "--output-dir", output_dir,
    ]


def test_produces_report(tmp_path):
    out = str(tmp_path / "report_out")
    with pytest.raises(SystemExit) as exc_info:
        main(_base_args(out))
    # report files should exist regardless of exit code
    assert os.path.isfile(os.path.join(out, "report.json"))
    assert os.path.isfile(os.path.join(out, "report.md"))


def test_exit_1_on_divergence(tmp_path):
    out = str(tmp_path / "report_out")
    with pytest.raises(SystemExit) as exc_info:
        main(_base_args(out))
    # fixture has injected divergence, so should be exit 1
    assert exc_info.value.code == 1


def test_exit_0_no_divergence(tmp_path):
    """When baseline == candidate, no divergence, exit 0."""
    out = str(tmp_path / "report_out")
    args = [
        "--baseline-signals", BASELINE_SIG,
        "--candidate-signals", BASELINE_SIG,   # same as baseline
        "--baseline-junit", BASELINE_XML,
        "--candidate-junit", BASELINE_XML,      # same as baseline
        "--output-dir", out,
    ]
    with pytest.raises(SystemExit) as exc_info:
        main(args)
    assert exc_info.value.code == 0


def test_report_keys(tmp_path):
    out = str(tmp_path / "report_out")
    with pytest.raises(SystemExit):
        main(_base_args(out))
    with open(os.path.join(out, "report.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    assert "first_divergence_ns" in data
    assert "changed_signals" in data
    assert "new_failures" in data
    assert "fixed_tests" in data
    assert "has_divergence" in data
    assert "has_new_failures" in data


def test_missing_file_exits_nonzero(tmp_path):
    out = str(tmp_path / "report_out")
    args = [
        "--baseline-signals", "/nonexistent/path/signals.csv",
        "--candidate-signals", CANDIDATE_SIG,
        "--baseline-junit", BASELINE_XML,
        "--candidate-junit", CANDIDATE_XML,
        "--output-dir", out,
    ]
    with pytest.raises(SystemExit) as exc_info:
        main(args)
    assert exc_info.value.code != 0


def test_html_report_generated(tmp_path):
    out = str(tmp_path / "report_out")
    args = _base_args(out) + ["--html"]
    with pytest.raises(SystemExit):
        main(args)
    assert os.path.isfile(os.path.join(out, "report.html"))
