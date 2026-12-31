"""Command-line interface for WaveDiff."""

import argparse
import sys
import os

from .vcd_parser import parse_signal_csv
from .junit_parser import parse_junit
from .differ import diff_runs
from .report import write_json, write_markdown, write_html


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wavediff",
        description="Compare two RTL simulation regression runs for divergence.",
    )
    parser.add_argument(
        "--baseline-signals",
        required=True,
        help="Path to baseline signal event CSV file.",
    )
    parser.add_argument(
        "--candidate-signals",
        required=True,
        help="Path to candidate signal event CSV file.",
    )
    parser.add_argument(
        "--baseline-junit",
        required=True,
        help="Path to baseline JUnit XML file.",
    )
    parser.add_argument(
        "--candidate-junit",
        required=True,
        help="Path to candidate JUnit XML file.",
    )
    parser.add_argument(
        "--output-dir",
        default="wd_report",
        help="Directory to write reports into (default: wd_report).",
    )
    parser.add_argument(
        "--html",
        action="store_true",
        help="Also generate an HTML report.",
    )
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    # Validate inputs exist
    for label, path in [
        ("baseline-signals", args.baseline_signals),
        ("candidate-signals", args.candidate_signals),
        ("baseline-junit", args.baseline_junit),
        ("candidate-junit", args.candidate_junit),
    ]:
        if not os.path.isfile(path):
            print(f"ERROR: file not found for --{label}: {path}")
            sys.exit(2)

    # Parse inputs
    baseline_events = parse_signal_csv(args.baseline_signals)
    candidate_events = parse_signal_csv(args.candidate_signals)
    baseline_tests = parse_junit(args.baseline_junit)
    candidate_tests = parse_junit(args.candidate_junit)

    # Compute diff
    result = diff_runs(
        baseline_events,
        candidate_events,
        baseline_tests,
        candidate_tests,
    )

    # Write reports
    json_path = write_json(result, args.output_dir)
    md_path = write_markdown(result, args.output_dir)
    print(f"Report written: {json_path}")
    print(f"Report written: {md_path}")

    if args.html:
        html_path = write_html(result, args.output_dir)
        print(f"Report written: {html_path}")

    # Summary
    if result.first_divergence_ns is not None:
        print(
            f"DIVERGENCE: first signal divergence at {result.first_divergence_ns} ns "
            f"({len(result.changed_signals)} changed signal(s))"
        )
    else:
        print("No signal divergence detected.")

    if result.new_failures:
        print(f"NEW FAILURES ({len(result.new_failures)}): " + ", ".join(result.new_failures))
    else:
        print("No new test failures.")

    if result.fixed_tests:
        print(f"FIXED TESTS ({len(result.fixed_tests)}): " + ", ".join(result.fixed_tests))

    # Exit code
    if result.first_divergence_ns is not None or result.new_failures:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
